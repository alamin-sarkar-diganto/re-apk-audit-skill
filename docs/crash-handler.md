# Crash-handler template

`templates/CrashHandler.kt` gives every rebuild an in-app crash log
screen, so a user report of "keep stopping" comes back with the actual
stack trace instead of a guess.

## Integrate

1. Copy `templates/CrashHandler.kt` into the app and fix the `package`
   line.
2. Install it as early as possible:

   ```kotlin
   class App : Application() {
       override fun onCreate() {
           super.onCreate()
           CrashHandler.install(this)
       }
   }
   ```

   No custom `Application` class? Call `CrashHandler.install(this)` at
   the top of the first Activity's `onCreate`.
3. Declare the log screen in `AndroidManifest.xml`:

   ```xml
   <activity android:name=".CrashLogActivity" android:exported="false"/>
   ```

## Behaviour

- On crash: stack trace + thread + timestamp are written to
  `filesDir/last_crash.txt`, then the previous handler runs (normal
  system crash dialog / process exit — nothing is swallowed).
- On next launch: the log screen opens once with the trace and a
  **Copy crash log** button, and the file is deleted so it never loops.
- The handler itself is wrapped so a failure while logging can never
  mask the original crash.

## Rules

- Ship it in debug/test builds always; in release builds it is still
  useful for beta testers — decide per project, and say so in the
  delivery report.
- The log contains only the stack trace. Never add tokens, user data,
  or file contents to it.
