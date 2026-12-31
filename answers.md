# 1. AntennaPod #8080: New main thread IO restrictions crash the app on next item playback

https://github.com/AntennaPod/AntennaPod/issues/8080

**LIKELY CAUSE:**
The app is executing a database read operation on the main UI thread when skipping or finishing a media item. In debug builds, AntennaPod checks for I/O operations running on the main thread and throws a `RuntimeException` to prevent UI lag or freezing.

**WHERE:**
`de.danoeh.antennapod.storage.database.PodDBAdapter`, `open()` method at line 407 (called from `DBReader.getNextInQueue()` at line 430).

**HOW TO FIX:**
1. Move the `DBReader.getNextInQueue()` call off the main thread onto a background thread or async task (such as an Executor, Coroutine, or RxJava stream).
2. Callback or post the result back to `PlaybackService` once the next queue item has been fetched.
3. Ensure playback state updates handle the asynchronous database response gracefully.

**SIMILAR REPORTS:**
AntennaPod #9018 - Related because it is the same app throwing the identical "I/O on main thread" assertion due to calling a `DBReader` database method directly on the main UI thread in a debug build.

**CONFIDENCE:**
High, because the stack trace clearly shows a database open attempt (`PodDBAdapter.open`) being triggered on the main thread via `DBReader.getNextInQueue()` during playback skipping.

---

# 2. AnkiDroid #1713: NPE on TouchEvent

https://github.com/ankidroid/Anki-Android/issues/1713

LIKELY CAUSE:
A second touch event was performed on the WebView while a card was being answered or transitioning. The `onTouch` handler passed the event to the WebView while its internal state was uninitialized or destroyed, triggering a `NullPointerException`.

WHERE:
`com.ichi2.anki.Reviewer$8.onTouch` at line 533 (calling `android.webkit.WebView.onTouchEvent` at line 5308).

HOW TO FIX:
1. Ignore or suppress touch events in `onTouch` while a card is currently being answered or updated.
2. Check if the WebView or its required state is valid/ready before forwarding touch events.
3. Temporarily disable user touch interaction on the Reviewer view during card transitions.

SIMILAR REPORTS:
AnkiDroid #1629 (also involves a `NullPointerException` in `WebView` triggered by user touch/swipe gestures while answering cards in `Reviewer`).

CONFIDENCE:
High, because the stack trace directly points to `Reviewer$8.onTouch` forwarding a touch event to `WebView.onTouchEvent`, matching the user's description of touching the screen a second time while an answer was processing.

---

# 3. Signal #6043: getActiveNotifications() throws an NPE on Android 6.0.1 (mostly Motorola ROMs)

https://github.com/signalapp/Signal-Android/issues/6043

LIKELY CAUSE:
The crash occurs when calling system framework code `NotificationManager.getActiveNotifications()`, which internally throws a `NullPointerException` on certain Android OS versions (specifically Android 6.0 / Motorola devices). The system service returns a null list reference (`ParceledListSlice`), causing the framework call to fail when the app tries to query active notifications.

WHERE:
`org.thoughtcrime.securesms.notifications.MessageNotifier.cancelActiveNotifications` at line 133

HOW TO FIX:
1. Wrap the call to `NotificationManager.getActiveNotifications()` inside a `try-catch` block catching `Exception` or `Throwable`.
2. Provide a fallback mechanism or fail silently if active notifications cannot be retrieved from the framework.
3. Allow `updateNotification()` to continue safely without crashing the background thread.

SIMILAR REPORTS:
none

CONFIDENCE:
High, because the stack trace clearly points directly to system framework code (`NotificationManager.getActiveNotifications`) invoked from `MessageNotifier.java:133`.

---

# 4. Signal #8997: Signal crashes on opening

https://github.com/signalapp/Signal-Android/issues/8997

LIKELY CAUSE:
The app crashes because SQLCipher cannot open the app's encrypted database file, throwing a "file is not a database" error. This usually occurs when the database file on disk has been corrupted or when the database is attempting to decrypt with an invalid key during app startup.

WHERE:
`org.thoughtcrime.securesms.database.JobDatabase`, in method `getAllJobSpecs` at line 106 (calling `SQLCipherOpenHelper.getReadableDatabase` at line 492).

HOW TO FIX:
1. Add error handling for corrupted databases when initializing `JobDatabase` during background job manager startup.
2. If database corruption is detected, safely delete or re-create the `JobDatabase` file since background job state can be safely cleared.
3. Validate database integrity or passphrase retrieval before attempting to execute raw SQL queries on startup.

SIMILAR REPORTS:
Signal #9074 and Signal #8781 — Both report the exact same `SQLiteException: file is not a database: , while compiling: select count(*) from sqlite_master;` error during app launch on the `signal-JobManager` thread.

CONFIDENCE:
High, because the stack trace explicitly points to a database corruption/decryption error (`SQLiteException`) occurring inside `JobDatabase.getAllJobSpecs` during startup.

---

# 5. Signal #5829: Crash while browsing GIFs (GIPHY)

https://github.com/signalapp/Signal-Android/issues/5829

LIKELY CAUSE:
The `GiphyFragment` receives a `null` list object when its loader finishes fetching GIF data. When `onLoadFinished` attempts to call `.isEmpty()` on this `List` reference without verifying that it is not null, a `NullPointerException` occurs. This typically happens when rapidly scrolling through the list before the GIF data loads properly or when the loader returns `null` on network/data errors.

WHERE:
`org.thoughtcrime.securesms.giph.ui.GiphyFragment`, method `onLoadFinished`, line 69

HOW TO FIX:
1. Add a null check for the data list inside `onLoadFinished` before calling `.isEmpty()`.
2. Handle the `null` data case gracefully by displaying an empty or error state in the UI.
3. Modify the underlying loader to return an empty list (`Collections.emptyList()`) instead of `null` on failure.

SIMILAR REPORTS:
none

CONFIDENCE:
high, because the stack trace explicitly shows a `NullPointerException` caused by invoking `List.isEmpty()` on a null object reference at `GiphyFragment.java:69`.

---

# 6. Thunderbird #1629: Attempting to save an attachment causes K-9 to enter a download loop

https://github.com/thunderbird/thunderbird-android/issues/1629

**LIKELY CAUSE:** The app is attempting to dismiss a `DialogFragment` after the activity has already saved its state (e.g., the user backgrounded the app or rotated the screen). Android throws this exception to prevent state loss because the system no longer guarantees the fragment will be there to receive the command.

**WHERE:** `com.fsck.k9.ui.messageview.MessageViewFragment`, method `removeDialog`, line 551.

**HOW TO FIX:**
1. Check if the activity is finishing or destroyed (`isFinishing()` or `isDestroyed()`) before calling `dismiss()` on the dialog.
2. Alternatively, use `dismissAllowingStateLoss()` instead of `dismiss()` if losing the dialog state upon rotation is acceptable.
3. Verify that the fragment is still added to the manager (`isAdded()`) before attempting to interact with its dialog.

**SIMILAR REPORTS:** Thunderbird #1583 is exactly the same crash occurring in the same class and method, confirming that background attachment operations are frequently completing after the UI has already saved its state.

**CONFIDENCE:** High, because the stack trace explicitly identifies the `IllegalStateException` caused by a `FragmentManager` transaction occurring after `onSaveInstanceState`, which is a classic lifecycle race condition in Android.

---

# 7. Signal #11526: NullPointerException related to voice messages on startup, version 5.20.1

https://github.com/signalapp/Signal-Android/issues/11526

**LIKELY CAUSE:** The application is attempting to access the proximity sensor, but the device’s `SensorManager` is returning `null` for the proximity sensor type. This happens because some Android devices do not have a hardware proximity sensor, and the code fails to account for this possibility before invoking it.

**WHERE:** `org.thoughtcrime.securesms.components.voice.VoiceNoteProximityWakeLockManager`, inside the `init` block (line 39).

**HOW TO FIX:**
1. Check if `sensorManager.getDefaultSensor(Sensor.TYPE_PROXIMITY)` returns `null` before assigning it.
2. If it is `null`, initialize the class without the proximity sensor or set a flag to disable proximity-based wake-lock behavior.
3. Wrap the initialization in a null-check to prevent the `NullPointerException`.

**SIMILAR REPORTS:** None. The past reports provided deal with database migration errors, missing SQLite tables, or argument exceptions, which are unrelated to hardware sensor initialization failures.

**CONFIDENCE:** High. The log clearly points to a `NullPointerException` triggered by an explicit non-null assertion or mandatory access on a sensor object that the system is unable to provide.

---

# 8. AnkiDroid #2822: android.database.sqlite.SQLiteException: no such table: col (code 1): , while compiling: SELECT ver FROM col at com.ichi2.anki.AnkiDb.queryScalar(AnkiDb.java:121)

https://github.com/ankidroid/Anki-Android/issues/2822

LIKELY CAUSE: The application is attempting to query a table named `col` that does not exist in the current database schema. This usually happens during an app update or database initialization when the expected schema version does not match the actual file on disk.

WHERE: `com.ichi2.libanki.Storage._upgradeSchema` at `Storage.java:82`.

HOW TO FIX:
1. Verify that the database schema migration logic correctly creates or validates the `col` table before querying it.
2. Ensure the `openCollection` process checks if the database is in a valid state before triggering `_upgradeSchema`.
3. Add a defensive `try-catch` block or a check for the table's existence (`PRAGMA table_info(col)`) to handle missing tables gracefully.

SIMILAR REPORTS: None. While other reports mention database issues, this is the only one specifically referencing a missing `col` table during a schema upgrade attempt.

CONFIDENCE: High, because the error message `no such table: col` clearly indicates the SQL compiler cannot find the target table during the schema upgrade phase.

---

# 9. WordPress #7041: Crash report 9.0 - 9.0.1: SecurityException in MediaBrowserActivity

https://github.com/wordpress-mobile/WordPress-Android/issues/7041

LIKELY CAUSE:
The app is attempting to access a content provider (Google Photos) that it does not have explicit permission to access. This occurs because the provider is not exported, and the app lacks the necessary URI permissions to read the underlying media file.

WHERE:
`org.wordpress.android.util.MediaUtils.downloadExternalMedia` at line 221.

HOW TO FIX:
1. Verify that the URI being accessed was granted temporary read permissions via `Intent.FLAG_GRANT_READ_URI_PERMISSION`.
2. Wrap the `ContentResolver` operations in a `try-catch` block specifically for `SecurityException` to prevent the app from crashing when access is denied.
3. If the URI is invalid or inaccessible, implement a fallback mechanism to handle the error gracefully instead of attempting to open the stream.

SIMILAR REPORTS:
WordPress #4555 and #6583. These reports are related because they also involve `SecurityException` crashes originating from `MediaUtils` when attempting to access third-party content providers without the proper permissions or exported status.

CONFIDENCE:
High; the stack trace explicitly identifies a `SecurityException` caused by a "Permission Denial" when calling `openInputStream` on a restricted content provider.

---

# 10. AnkiDroid #17999: Card Browser: crash when managing columns

https://github.com/ankidroid/Anki-Android/issues/17999

**LIKELY CAUSE:** 
The crash happens because the adapter attempts to notify dataset changes (`refreshDataset()`) synchronously inside `ItemTouchHelper`'s `clearView()` callback while the `RecyclerView` is still processing touch events, scrolling, or finishing layout calculations. `RecyclerView` throws an `IllegalStateException` if any adapter `notify*` method is invoked while layout or scrolling is currently active.

**WHERE:** 
- **Class:** `com.ichi2.anki.browser.BrowserColumnSelectionAdapter`
- **Method:** `refreshDataset`
- **Line:** `BrowserColumnSelectionAdapter.kt:117` (invoked via `BrowserColumnSelectionFragment.kt:190`)

**HOW TO FIX:** 
1. Post the data update to the `RecyclerView` handler queue using `recyclerView.post { adapter.refreshDataset() }` so it executes after layout computation completes.
2. Check `recyclerView.isComputingLayout` before calling notify methods if updating state immediately.
3. Avoid calling adapter notification methods synchronously inside `ItemTouchHelper.Callback.clearView()`.

**SIMILAR REPORTS:** 
- **AnkiDroid #20557:** Identical crash in the same app and component (`BrowserColumnSelectionAdapter.refreshDataset`) caused by triggering adapter layout notifications while `ItemTouchHelper` finishes a drag action or layout pass.

**CONFIDENCE:** 
High, because the stack trace explicitly shows `notifyItemRangeChanged` being called from `refreshDataset` inside `ItemTouchHelper.clearView()` while `RecyclerView` checks `assertNotInLayoutOrScroll`.

---

