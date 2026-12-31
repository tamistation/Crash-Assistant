# 1. AntennaPod #8080: New main thread IO restrictions crash the app on next item playback

https://github.com/AntennaPod/AntennaPod/issues/8080

**LIKELY CAUSE:**
The app crashed because a database read was performed on the main thread during media playback. When playback skipped or ended, `LocalPSMP.endPlayback` attempted to fetch the next queue item via `DBReader.getNextInQueue()`, which triggered a main-thread I/O check when opening the database.

**WHERE:**
`de.danoeh.antennapod.storage.database.PodDBAdapter`, method `open()`, line 407

**HOW TO FIX:**
1. Move the `getNextInQueue()` database call to an asynchronous background thread or coroutine.
2. Update `LocalPSMP.endPlayback` / `PlaybackService` to handle fetching the next queue item asynchronously.
3. Pass the resulting queue item back to the main thread once loaded to proceed with playback.

**SIMILAR REPORTS:**
- AntennaPod #9018: Shares the same `RuntimeException: I/O on main thread` crash caused by invoking `PodDBAdapter.open()` via `DBReader` on the main thread in debug builds.

- **high**: The stack trace directly shows `java.lang.RuntimeException: I/O on main thread` thrown from `PodDBAdapter.open` called on the main thread during playback execution.

---

# 2. AnkiDroid #1713: NPE on TouchEvent

https://github.com/ankidroid/Anki-Android/issues/1713

LIKELY CAUSE:
The crash occurs because a touch event is being dispatched to a `WebView` that is in an inconsistent state, likely because the `Reviewer` is in the middle of a card state transition. When a second touch occurs during this transition, the `WebView` attempts to process the event, but its internal state is null or uninitialized.

WHERE:
Class: `android.webkit.WebView`
Method: `onTouchEvent`
Line: 5308

HOW TO FIX:
1. Add a check in `Reviewer.java` to ignore or block touch events if the card state is currently "answering" or in transition.
2. In the `onTouch` method (line 533), verify that the `WebView` is initialized and attached before passing the touch event down to the view.
3. Consider using a flag to disable touch interactions globally during the brief interval between the user's input and the UI update to prevent race conditions.

SIMILAR REPORTS:
None. While other reports involve touch events and `NullPointerException` crashes, they occur in different UI components (e.g., `DragSortListView`, `MultiWaveView`) or different contexts, making them unrelated to this specific `WebView` lifecycle issue.

- medium: The log clearly points to a `NullPointerException` inside the Android system's `WebView.onTouchEvent`, but the root cause is our custom `Reviewer` logic allowing touch events to reach the `WebView` while it is in an invalid state.

---

# 3. Signal #6043: getActiveNotifications() throws an NPE on Android 6.0.1 (mostly Motorola ROMs)

https://github.com/signalapp/Signal-Android/issues/6043

LIKELY CAUSE:
When updating notifications, the app calls `NotificationManager.getActiveNotifications()`. On certain Android 6.0.1 device implementations, the system service returns a null internal list structure, causing a `NullPointerException` when Android attempts to call `getList()`.

WHERE:
`org.thoughtcrime.securesms.notifications.MessageNotifier`, method `cancelActiveNotifications`, line 133.

HOW TO FIX:
1. Wrap the call to `NotificationManager.getActiveNotifications()` in a `try-catch` block for `NullPointerException` (or RuntimeException).
2. Fall back gracefully when the active notifications list cannot be fetched by returning an empty array/list.

SIMILAR REPORTS:
none

- high: the log alone proves why it crashed

---

# 4. Signal #8997: Signal crashes on opening

https://github.com/signalapp/Signal-Android/issues/8997

LIKELY CAUSE: The SQLCipher database file has become corrupted, making it unreadable by the app. This is often caused by unexpected power loss or file system errors that interrupt a database write operation, resulting in a header or structural error that triggers the "file is not a database" exception.

WHERE: `org.thoughtcrime.securesms.database.JobDatabase.getAllJobSpecs` (called via `SQLCipherOpenHelper.getReadableDatabase`)

HOW TO FIX:
1. Verify if a backup file exists in the device storage to allow for data restoration.
2. If no backup is available, the only way to restore app functionality is to clear the application data (Warning: this will permanently delete all local messages and chat history).
3. If corruption happens frequently, check if the device is experiencing hardware storage degradation or if the app is being force-killed during heavy background database operations.

SIMILAR REPORTS:
- Signal #9074: Matches the exact exception, indicating a corrupted database state preventing app launch.
- Signal #8781: Also confirms the same "file is not a database" error, preventing initialization. 
(These are high-confidence matches as the stack traces are identical).

---

# 5. Signal #5829: Crash while browsing GIFs (GIPHY)

https://github.com/signalapp/Signal-Android/issues/5829

LIKELY CAUSE: The app attempts to check if a list of GIFs is empty, but the list object itself is null. This occurs when the data loader returns a null result, likely triggered by rapid scrolling before the background operation completes.

WHERE: `org.thoughtcrime.securesms.giph.ui.GiphyFragment.onLoadFinished`, line 69.

HOW TO FIX:
1. Add a null check for the list object at the start of the `onLoadFinished` method.
2. If the list is null, return early or handle it as an empty state.
3. Ensure the UI update logic does not attempt to interact with the list if it has not been initialized.

SIMILAR REPORTS: None. (The provided AnkiDroid reports involve similar `onLoadFinished` lifecycle patterns but are caused by different data structures).

- high: The stack trace explicitly identifies the `NullPointerException` when calling `.isEmpty()` on a null reference within the specified fragment.

---

# 6. Thunderbird #1629: Attempting to save an attachment causes K-9 to enter a download loop

https://github.com/thunderbird/thunderbird-android/issues/1629

**LIKELY CAUSE:** The app is attempting to update or dismiss a `DialogFragment` via a background task callback after the activity has already saved its state. Because the FragmentManager prevents changes after `onSaveInstanceState` to avoid data loss, it triggers an `IllegalStateException`.

**WHERE:** `com.fsck.k9.ui.messageview.MessageViewFragment.removeDialog` at line 551 (called from `MessageViewFragment.java:648`).

**HOW TO FIX:**
1. Check `isAdded()` and `isStateSaved()` on the fragment before attempting to interact with the FragmentManager.
2. If `isStateSaved()` is true, defer the dismiss action or simply return early, as the UI will be recreated with the correct state.
3. Consider using `commitAllowingStateLoss()` if the specific dialog state is not critical, though checking the state first is the preferred best practice.

**SIMILAR REPORTS:** 
- **Thunderbird #1583:** High; it is the exact same stack trace occurring in the same class and method, confirming this is a persistent issue when background attachment tasks complete while the activity is in the background.

*Warning: Ensure any changes made to handle fragment transactions do not inadvertently leave the user stuck with a non-responsive dialog when they return to the app.*

---

# 7. Signal #11526: NullPointerException related to voice messages on startup, version 5.20.1

https://github.com/signalapp/Signal-Android/issues/11526

**LIKELY CAUSE:** The app is crashing because it tries to access the device's proximity sensor, but it receives a `null` value from the system. This indicates that the device either lacks a proximity sensor or the sensor is currently unavailable, and the code lacks a null check before proceeding.

**WHERE:** `org.thoughtcrime.securesms.components.voice.VoiceNoteProximityWakeLockManager.<init>`, line 39.

**HOW TO FIX:**
1. Update the constructor to check if `sensorManager.getDefaultSensor(Sensor.TYPE_PROXIMITY)` returns `null`.
2. If it is `null`, handle the case gracefully (e.g., by initializing with a null sensor reference or skipping the proximity lock logic).
3. Ensure that subsequent calls to the manager check for this null state before attempting to register or use the sensor.

**SIMILAR REPORTS:** None. The previous reports relate to database migrations, missing table errors, or incorrect parameter handling, which are unrelated to this sensor-based `NullPointerException`.

**RATING:** high

---

