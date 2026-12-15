package com.jack.somdual;

import java.io.*;
import java.nio.file.Files;
import java.nio.file.StandardCopyOption;

/** App-private files. Stage beside the destination so a failed commit leaves it intact. */
final class SaveManager {
    private SaveManager() {}

    static void replace(File target, byte[] bytes) throws IOException {
        File tmp = File.createTempFile("som-", ".tmp", target.getParentFile());
        try {
            try (FileOutputStream out = new FileOutputStream(tmp)) {
                out.write(bytes);
                out.getFD().sync();
            }
            Files.move(tmp.toPath(), target.toPath(), StandardCopyOption.ATOMIC_MOVE,
                    StandardCopyOption.REPLACE_EXISTING);
        } finally {
            tmp.delete();
        }
    }

    static byte[] read(File file, int max) throws IOException {
        try (FileInputStream stream = new FileInputStream(file);
             DataInputStream in = new DataInputStream(stream)) {
            long size = stream.getChannel().size();
            if (size > max) throw new IOException("File too large");
            byte[] bytes = new byte[(int) size];
            in.readFully(bytes);
            return bytes;
        }
    }

    /** The first max bytes of a file, however long it is. */
    static byte[] head(File file, int max) throws IOException {
        try (FileInputStream stream = new FileInputStream(file);
             DataInputStream in = new DataInputStream(stream)) {
            byte[] bytes = new byte[(int) Math.min(max, stream.getChannel().size())];
            in.readFully(bytes);
            return bytes;
        }
    }

    static byte[] battery(File file) throws IOException {
        if (Files.notExists(file.toPath())) return null;
        byte[] bytes = read(file, SaveImport.SIZE);
        if (bytes.length != SaveImport.SIZE) throw new IOException("Incomplete save");
        return bytes;
    }

    /** The app's battery file is there but isn't the game's 8 KB. The app always writes it whole (a .tmp, then renamed),
     *  so only damage from outside makes one. Codex's 0.48 refused such a file everywhere (START GAME, every load,
     *  IMPORT SAVE), which left clearing the app's data as the only way on; since our 0.48 it is set aside instead. */
    static boolean damaged(File file) { return file.exists() && file.length() != SaveImport.SIZE; }

    static final String DAMAGED = "som-damaged.srm";

    /** A damaged battery file, kept as som-damaged.srm (the newest one kept) and taken out of the way: where the game's
     *  own check finds games in it (a longer file, as RetroArch pads one: its first 8 KB), those become the battery file,
     *  else there is none and the game starts with no saves. Returns the saved games it kept. */
    static int setAside(File file) throws IOException {
        byte[] raw = head(file, SaveImport.MAX_READ);
        replace(new File(file.getParentFile(), DAMAGED), raw);
        byte[] good = SaveImport.take(raw);
        if (good != null) { replace(file, good); return SaveImport.count(SaveImport.files(good)); }
        Files.delete(file.toPath());
        return 0;
    }

    /** The games in the battery file, a bit each: 0 with none, or with a damaged file (which IMPORT SAVE sets aside). */
    static int occupied(File file) throws IOException {
        if (damaged(file)) return 0;
        byte[] bytes = battery(file);
        return bytes == null ? 0 : SaveImport.files(bytes);
    }

    static void install(File file, byte[] bytes) throws IOException {
        if (bytes.length != SaveImport.SIZE) throw new IOException("Invalid save size");
        if (damaged(file)) {                         // kept as it was, then replaced: never refused (0.48)
            replace(new File(file.getParentFile(), DAMAGED), head(file, SaveImport.MAX_READ));
            replace(file, bytes);
            return;
        }
        byte[] previous = battery(file);
        if (previous != null && SaveImport.files(previous) != 0)
            replace(new File(file.getParentFile(), "som-before-import.srm"), previous);
        replace(file, bytes);
    }
}
