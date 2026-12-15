package com.jack.somdual;

import java.util.concurrent.CountDownLatch;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** A timed-out queued operation cannot run later. Once claimed, native work
 * must finish before its caller can inspect the result or change sessions. */
final class EmuJob implements Runnable {
    private final AtomicBoolean claimed = new AtomicBoolean();
    private final CountDownLatch done = new CountDownLatch(1);
    private final Runnable task;

    EmuJob(Runnable task) { this.task = task; }

    @Override public void run() {
        if (!claimed.compareAndSet(false, true)) return;
        try { task.run(); } finally { done.countDown(); }
    }

    boolean await(long ms) {
        boolean interrupted = false;
        try {
            try {
                if (done.await(ms, TimeUnit.MILLISECONDS)) return true;
            } catch (InterruptedException e) { interrupted = true; }
            if (claimed.compareAndSet(false, true)) return false;
            for (;;) {
                try { done.await(); return true; }
                catch (InterruptedException e) { interrupted = true; }
            }
        } finally {
            if (interrupted) Thread.currentThread().interrupt();
        }
    }
}
