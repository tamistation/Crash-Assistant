# 1. AntennaPod #8080: New main thread IO restrictions crash the app on next item playback

https://github.com/AntennaPod/AntennaPod/issues/8080

LIKELY CAUSE:
The app crashed because a database read operation was executed directly on the main (UI) thread while processing playback control actions. AntennaPod's debug builds check that I/O operations do not run on the main thread to prevent UI freezing. When `PlaybackService` called `DBReader.getNextInQueue()`, `PodDBAdapter.open()` detected that it was on the main thread and threw a `RuntimeException`.

WHERE:
Class `de.danoeh.antennapod.storage.database.PodDBAdapter`, method `open`, line 407 (called via `DBReader.getNextInQueue` at line 430 and `PlaybackService.getNextInQueue` at line 1083).

HOW TO FIX:
1. Move the `getNextInQueue` database call in `PlaybackService` onto a background worker thread or coroutine.
2. Modify playback transition methods (such as `endPlayback` and `skip`) to handle queue retrieval asynchronously.
3. Use callbacks or listeners to handle the retrieved queue item once background processing completes.

SIMILAR REPORTS:
AntennaPod #9018: Both reports involve debug build crashes in AntennaPod caused by calling `DBReader` / `PodDBAdapter.open` on the main thread, triggering the "I/O on main thread" exception.

CONFIDENCE:
high: The stack trace explicitly states `java.lang.RuntimeException: I/O on main thread` originating from `PodDBAdapter.open` during a database lookup on the main thread.

---

# 2. AnkiDroid #1713: NPE on TouchEvent

https://github.com/ankidroid/Anki-Android/issues/1713

LIKELY CAUSE:
A `NullPointerException` occurred inside `WebView.onTouchEvent` when processing a touch gesture. This happens because a touch event was dispatched to the `WebView` while a card was being answered, causing the framework to access internal view state or references that had already been cleared or invalidated during the card update.

WHERE:
`com.ichi2.anki.Reviewer$8.onTouch` at line 533 (calling `android.webkit.WebView.onTouchEvent` at line 5308)

HOW TO FIX:
1. Ignore or disable touch listener events while a card answer or transition is currently in progress.
2. Check that the `WebView` reference and its state are valid before forwarding touch events via `onTouch`.
3. Wrap calls to `WebView.onTouchEvent` in a try-catch block to gracefully handle framework-level touch exceptions during view transitions.

SIMILAR REPORTS:
none

CONFIDENCE:
medium: The stack trace clearly shows where the crash occurred in `Reviewer.java` line 533 calling `WebView.onTouchEvent`, but the precise internal field that was null inside Android framework's `WebView` cannot be determined from the log alone.

---

# 3. Signal #6043: getActiveNotifications() throws an NPE on Android 6.0.1 (mostly Motorola ROMs)

https://github.com/signalapp/Signal-Android/issues/6043

LIKELY CAUSE: The app is attempting to retrieve a list of active notifications from the system, but the `NotificationManager` is returning a null object where a `ParceledListSlice` is expected. This causes a `NullPointerException` when the app tries to call `.getList()` on that null reference.

WHERE: `org.thoughtcrime.securesms.notifications.MessageNotifier.cancelActiveNotifications` at line 133, called within the `doInBackground` method of an `AsyncTask` in `ConversationActivity.java`.

HOW TO FIX:
1. Add a null check before calling `.getList()` on the result of `getActiveNotifications()`.
2. Wrap the `getActiveNotifications()` call in a try-catch block to handle potential system-level exceptions or unexpected null returns from the Android framework.
3. Ensure the app handles cases where the `NotificationManager` service might be unavailable or returning incomplete data on older Android versions (specifically 6.0.1).

SIMILAR REPORTS: none (The provided past reports refer to different types of exceptions or different areas of the code).

CONFIDENCE: High, because the stack trace explicitly identifies the location of the `NullPointerException` and the specific method call that fails.

---

# 4. Signal #8997: Signal crashes on opening

https://github.com/signalapp/Signal-Android/issues/8997

LIKELY CAUSE:
The app crashed due to an unhandled `SQLiteException` stating "file is not a database" during SQLCipher initialization. This occurs when the database file has become corrupted or cannot be decrypted using the stored encryption key. As a result, the `signal-JobManager` background thread threw a fatal exception when trying to read the database during app startup.

WHERE:
`org.thoughtcrime.securesms.database.helpers.SQLCipherOpenHelper`, method `getReadableDatabase()`, line 492.

HOW TO FIX:
1. Catch `SQLiteException` during database opening to prevent the app from crashing on startup.
2. Add a fallback mechanism to handle database corruption gracefully and inform the user.
3. Provide an option to restore from a backup, warning users that clearing app data or reinstalling will result in losing their local message history.

SIMILAR REPORTS:
- Signal #9074: Crashed on startup with the exact same `SQLiteException` ("file is not a database") on the `signal-JobManager` thread.
- Signal #8781: Crashed on startup with the same `SQLiteException` failure when opening the database.

CONFIDENCE:
High, because the stack trace directly identifies the fatal `SQLiteException` thrown during `JobDatabase.getAllJobSpecs()`.

---

# 5. Signal #5829: Crash while browsing GIFs (GIPHY)

https://github.com/signalapp/Signal-Android/issues/5829

LIKELY CAUSE:
The app attempts to call `List.isEmpty()` on a `List` object returned to `onLoadFinished()` in `GiphyFragment`, but the list object is null. This happens when loading GIPHY images fails or returns a null result, causing an unhandled `NullPointerException`.

WHERE:
Class `org.thoughtcrime.securesms.giph.ui.GiphyFragment`, method `onLoadFinished`, line 69 (`GiphyFragment.java:69`).

HOW TO FIX:
1. Check if the list is null in `GiphyFragment.onLoadFinished` before calling `isEmpty()`.
2. Handle the null case by treating it as an empty list or showing an appropriate empty/error view.

SIMILAR REPORTS:
none

CONFIDENCE:
high: The stack trace explicitly states a `NullPointerException` when attempting to call `isEmpty()` on a null object reference inside `GiphyFragment.onLoadFinished` at line 69.

---

# 6. Thunderbird #1629: Attempting to save an attachment causes K-9 to enter a download loop

https://github.com/thunderbird/thunderbird-android/issues/1629

LIKELY CAUSE:
The app attempts to dismiss a dialog fragment after `onSaveInstanceState()` has already been called on the host Activity or Fragment. Performing a fragment transaction—including dismissing a dialog via standard commit—after the instance state is saved triggers an `IllegalStateException` to prevent state loss.

WHERE:
`com.fsck.k9.ui.messageview.MessageViewFragment.removeDialog` at line 551

HOW TO FIX:
1. Use `dismissAllowingStateLoss()` instead of `dismiss()` when closing the dialog from an asynchronous callback.
2. Check whether the fragment is added and not in a saved state before attempting to update the UI or dismiss dialogs.
3. Bind background task completion callbacks to the fragment's lifecycle so they do not execute after `onSaveInstanceState()`.

SIMILAR REPORTS:
Thunderbird #1583 - Exact same crash stack trace and root cause when removing a dialog after downloading or saving attachments in `MessageViewFragment`.

CONFIDENCE:
high: The stack trace directly shows `IllegalStateException: Can not perform this action after onSaveInstanceState` originating from `DialogFragment.dismiss()` inside `MessageViewFragment.removeDialog()`.

---

# 7. Signal #11526: NullPointerException related to voice messages on startup, version 5.20.1

https://github.com/signalapp/Signal-Android/issues/11526

LIKELY CAUSE:
The app attempts to retrieve the proximity sensor via `SensorManager.getDefaultSensor(Sensor.TYPE_PROXIMITY)` during the initialization of `VoiceNoteProximityWakeLockManager`. On devices that lack a physical proximity sensor, `getDefaultSensor()` returns `null`, triggering an unhandled Kotlin `NullPointerException` due to a non-null type requirement.

WHERE:
`org.thoughtcrime.securesms.components.voice.VoiceNoteProximityWakeLockManager.<init>` at line 39

HOW TO FIX:
1. Make the proximity `Sensor` reference nullable inside `VoiceNoteProximityWakeLockManager`.
2. Safely check if the proximity sensor is available before attempting to register listener callbacks or acquire wake locks.
3. Fall back gracefully when the device does not feature a proximity sensor.

SIMILAR REPORTS:
none

CONFIDENCE:
high: The stack trace explicitly states the missing non-null check on `sensorManager.getDefaultSensor(Sensor.TYPE_PROXIMITY)` and identifies the exact line of code causing the crash.

---

# 8. AnkiDroid #2822: android.database.sqlite.SQLiteException: no such table: col (code 1): , while compiling: SELECT ver FROM col at com.ichi2.anki.AnkiDb.queryScalar(AnkiDb.java:121)

https://github.com/ankidroid/Anki-Android/issues/2822

LIKELY CAUSE:
An uncaught `SQLiteException` occurred because the app attempted to execute a `SELECT ver FROM col` query on an SQLite database that does not contain the `col` table. This happens when attempting to open or upgrade an uninitialized, missing, or corrupted database file.

WHERE:
`com.ichi2.libanki.Storage._upgradeSchema` at line 82

HOW TO FIX:
1. Check if the database file is valid and initialized before performing schema queries.
2. Catch `SQLiteException` during collection opening to prevent the app from crashing.
3. Prompt the user to restore from a backup or recreate the collection if the database is missing core tables. (Note: Restoring or resetting collection data will cause users to lose unbacked-up data).

SIMILAR REPORTS:
none

CONFIDENCE:
high: The stack trace directly identifies the missing database table (`col`) during `_upgradeSchema` execution at `Storage.java:82`.

---

# 9. WordPress #7041: Crash report 9.0 - 9.0.1: SecurityException in MediaBrowserActivity

https://github.com/wordpress-mobile/WordPress-Android/issues/7041

LIKELY CAUSE:
The app crashed because it attempted to open an input stream for a content URI provided by Google Photos (`MediaContentProvider`) without having permission to access it. When `MediaBrowserActivity` tried to process shared media on launch, accessing the unexported provider threw a `SecurityException`.

WHERE:
`org.wordpress.android.util.MediaUtils.downloadExternalMedia` at line 221

HOW TO FIX:
1. Wrap the call to open the input stream from the `ContentResolver` inside a `try-catch` block for `SecurityException`.
2. Handle access failures gracefully by displaying an error message or toast to the user instead of letting the app crash.
3. Ensure URI read permissions (`Intent.FLAG_GRANT_READ_URI_PERMISSION`) are properly checked or requested when handling shared media intents.

SIMILAR REPORTS:
WordPress #4555 (also involved a `SecurityException` thrown in `MediaUtils.downloadExternalMedia` when attempting to open a content provider stream without proper permissions)

CONFIDENCE:
high: The stack trace directly identifies the `SecurityException` caused by a permission denial when accessing an unexported `MediaContentProvider`.

---

# 10. AnkiDroid #17999: Card Browser: crash when managing columns

https://github.com/ankidroid/Anki-Android/issues/17999

LIKELY CAUSE:
The app attempted to update the dataset using `notifyItemRangeChanged` inside the `clearView` callback of `ItemTouchHelper` while a drag/scroll gesture was still resolving. `RecyclerView` throws an `IllegalStateException` if adapter notifications are dispatched while it is currently computing layout or finishing scrolling animations.

WHERE:
`com.ichi2.anki.browser.BrowserColumnSelectionAdapter.refreshDataset` at line 117 (called from `BrowserColumnSelectionFragment$setupRecyclerView$callback$1.clearView` at line 190)

HOW TO FIX:
1. Wrap the call to `refreshDataset` inside `recyclerView.post { ... }` so the adapter notification runs after layout computation finishes.
2. Verify if `recyclerView.isComputingLayout` is true before notifying adapter changes.
3. Postpone dataset modifications until `ItemTouchHelper` drag and drop recovery animations complete fully.

SIMILAR REPORTS:
AnkiDroid #20557 - Same issue where `BrowserColumnSelectionAdapter.refreshDataset` throws `IllegalStateException` while `RecyclerView` is layout/scroll computing during drag-and-drop cleanup.

CONFIDENCE:
high: The stack trace directly shows `RecyclerView.assertNotInLayoutOrScroll` failing during `BrowserColumnSelectionAdapter.refreshDataset` execution inside `ItemTouchHelper` recovery animation cleanup.

---

