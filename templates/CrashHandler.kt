// Crash-handler template for rebuilds made with the re-apk-audit skill.
//
// Why: a rebuild that "keep stopping" on the user's phone with no log is
// undebuggable. Install this handler and the next launch shows the crash
// log on screen, ready to copy/share back to the developer.
//
// Integration (2 minutes):
//   1. Copy this file into your app, fix the package line.
//   2. In Application.onCreate() (or first Activity): CrashHandler.install(this)
//   3. No manifest change needed. The log screen is a plain Activity
//      started via an explicit intent, so declare it in the manifest:
//        <activity android:name=".CrashLogActivity" android:exported="false"/>
//   Docs: docs/crash-handler.md
package com.example.app

import android.app.Activity
import android.content.ClipData
import android.content.ClipboardManager
import android.content.Context
import android.content.Intent
import android.os.Bundle
import android.widget.Button
import android.widget.LinearLayout
import android.widget.ScrollView
import android.widget.TextView
import android.widget.Toast
import java.io.File
import java.io.PrintWriter
import java.io.StringWriter
import kotlin.system.exitProcess

object CrashHandler {
    private const val LOG_FILE = "last_crash.txt"
    private const val MAX_LOG_BYTES = 64 * 1024 // F-13 cap

    fun install(context: Context) {
        val app = context.applicationContext
        val previous = Thread.getDefaultUncaughtExceptionHandler()
        Thread.setDefaultUncaughtExceptionHandler { thread, error ->
            try {
                val sw = StringWriter()
                error.printStackTrace(PrintWriter(sw))
                val full = "Thread: ${thread.name}\n" +
                    "Time: ${java.util.Date()}\n\n$sw"
                File(app.filesDir, LOG_FILE).writeText(
                    if (full.length > MAX_LOG_BYTES)
                        full.take(MAX_LOG_BYTES) + "\n...[truncated]"
                    else full
                )
            } catch (_: Exception) { /* never crash the crash handler */ }
            previous?.uncaughtException(thread, error) ?: exitProcess(1)
        }
        // Show the previous crash once, on next launch.
        // F-13: pass the file PATH, not the text (Intent extra size limit);
        // activity deletes the log only after displaying it.
        val log = File(app.filesDir, LOG_FILE)
        if (log.exists() && log.length() > 0) {
            app.startActivity(
                Intent(app, CrashLogActivity::class.java)
                    .putExtra(CrashLogActivity.EXTRA_LOG_PATH, log.absolutePath)
                    .addFlags(Intent.FLAG_ACTIVITY_NEW_TASK)
            )
        }
    }
}

class CrashLogActivity : Activity() {
    companion object { const val EXTRA_LOG_PATH = "crash_log_path" }

    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val logFile = intent.getStringExtra(EXTRA_LOG_PATH)?.let { File(it) }
        val log = logFile?.takeIf { it.exists() }?.readText()?.take(64 * 1024)
            ?: "(no log)"
        logFile?.delete() // delete only after reading for display
        val text = TextView(this).apply {
            this.text = "The app crashed last time. Please copy this log " +
                        "and send it to the developer:\n\n$log"
            textSize = 12f
            setPadding(32, 32, 32, 32)
            setTextIsSelectable(true)
        }
        val copy = Button(this).apply {
            this.text = "Copy crash log"
            setOnClickListener {
                val cm = getSystemService(CLIPBOARD_SERVICE) as ClipboardManager
                cm.setPrimaryClip(ClipData.newPlainText("crash log", log))
                Toast.makeText(this@CrashLogActivity, "Copied", Toast.LENGTH_SHORT).show()
            }
        }
        setContentView(LinearLayout(this).apply {
            orientation = LinearLayout.VERTICAL
            addView(copy)
            addView(ScrollView(this@CrashLogActivity).apply { addView(text) })
        })
    }
}
