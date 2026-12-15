package com.jack.somdual;

import java.io.File;
import java.io.IOException;
import java.nio.file.Files;
import java.util.Arrays;
import java.util.concurrent.CountDownLatch;

public final class MaintenanceTest {
    static int checks;
    static void check(boolean value) {
        if (!value) throw new AssertionError("Check " + (checks + 1));
        checks++;
    }

    public static void main(String[] args) throws Exception {
        File dir = Files.createTempDirectory("som-test").toFile();
        File target = new File(dir, "battery");
        File backup = new File(dir, "som-before-import.srm");
        try {
            check(SaveManager.occupied(target) == 0);
            byte[] old = new byte[SaveImport.SIZE], next = new byte[SaveImport.SIZE];
            old[0] = (byte) SaveImport.USED;
            old[SaveImport.END_AT] = (byte) SaveImport.END;
            next[3] = 9;
            SaveManager.install(target, old);
            check(SaveManager.occupied(target) == 1);
            check(backup.mkdir());
            try { SaveManager.install(target, next); throw new AssertionError("Replaced backup directory"); }
            catch (IOException expected) { check(Arrays.equals(old, SaveManager.battery(target))); }
            check(backup.delete());
            SaveManager.install(target, next);
            check(Arrays.equals(old, SaveManager.battery(backup)));
            check(Arrays.equals(next, SaveManager.battery(target)));
            // 0.48: a damaged battery file (not 8 KB) never blocks: IMPORT SAVE keeps it aside and replaces it
            File damaged = new File(dir, SaveManager.DAMAGED);
            SaveManager.replace(target, new byte[4]);
            check(SaveManager.damaged(target) && SaveManager.occupied(target) == 0);
            SaveManager.install(target, old);
            check(Arrays.equals(old, SaveManager.battery(target)) && damaged.length() == 4);
            // start-up's way: a longer file keeps the games in its first 8 KB (as RetroArch pads one)
            byte[] padded = Arrays.copyOf(old, SaveImport.SIZE + 100);
            SaveManager.replace(target, padded);
            check(SaveManager.setAside(target) == 1 && Arrays.equals(old, SaveManager.battery(target))
                  && Arrays.equals(padded, SaveManager.read(damaged, SaveImport.MAX_READ)));
            // a cut-short one has none the game can take: kept aside, and no battery file, so the game starts with none
            SaveManager.replace(target, Arrays.copyOf(old, 100));
            check(SaveManager.setAside(target) == 0 && !target.exists() && damaged.length() == 100);
            check(SaveManager.occupied(target) == 0);
            check(dir.list().length == 2);              // the backup and the damaged copy: no .tmp left behind
        } finally {
            backup.delete(); target.delete(); new File(dir, SaveManager.DAMAGED).delete(); dir.delete();
        }

        ControllerState input = new ControllerState();
        for (int i = 0; i < 3; i++) {
            input.stick(i, 1);
            input.button(i, 2, true);
            check(input.held(i) == 3);
            input.button(i, 2, false);
            check(input.held(i) == 1);
            input.button(i, 4, true);
        }
        input.clear();
        for (int i = 0; i < 3; i++) check(input.held(i) == 0);

        EmuJob cancelled = new EmuJob(() -> { throw new AssertionError("Late job"); });
        check(!cancelled.await(1));
        cancelled.run();
        CountDownLatch running = new CountDownLatch(1);
        int[] result = {0};
        EmuJob active = new EmuJob(() -> {
            running.countDown();
            try { Thread.sleep(30); } catch (InterruptedException e) { throw new AssertionError(e); }
            result[0]++;
        });
        Thread worker = new Thread(active);
        worker.start();
        running.await();
        check(active.await(1));
        check(result[0] == 1);
        worker.join();
        System.out.println(checks + " maintenance checks passed");
    }
}
