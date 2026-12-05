package com.jack.somdual;

import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;
import java.security.MessageDigest;
import java.util.ArrayList;
import java.util.Collections;
import java.util.HashMap;
import java.util.List;
import java.util.Map;
import java.util.function.BooleanSupplier;

/** The Dual's RetroAchievements (0.33) on the PC: Ra.java and Native.java as they are in the APK, over native/rajni.c +
 *  ra.c + rcheevos built for the PC (with testlib.c standing in for the core's WRAM and battery RAM), talking HTTP to
 *  mockserver.py (never RA's server). The main thread plays the UI thread. After Portrait of Ruin Dual's 0.29 test,
 *  with this game's made-up set (tests/ra/mock, under the ROM's real hash) and its own parts: the text in the game's
 *  letters (Ra.plain), the bonus set's card, and CONTINUE (a state's progress put back before its set has come).
 *  0.34, Portrait of Ruin Dual 0.29 and 0.30's checks: RA's pictures (made-up PNGs from the mock) fetched once at the
 *  first load, by plain names from the image host only, kept, on the cards and the page; RA's warning entries (by ID
 *  and by title) out of the list, the counts and the cards, their unlocks still sent.
 *  tests/ra/jvm/jvm.sh builds and runs it.
 *  java -Djava.library.path=LIB com.jack.somdual.RaJniTest URL WORKDIR ROM */
public class RaJniTest {
    static native void host(String url);
    static native void clock(boolean frames);
    static native void live(boolean on);
    static native int pending();
    static native void frames(int n);
    static native void poke(int addr, byte[] b);
    static native byte[] progressSave();
    static native boolean progressLoad(byte[] b);

    static int checks, fails;
    static final List<String[]> cards = Collections.synchronizedList(new ArrayList<String[]>());
    static final List<String> says = Collections.synchronizedList(new ArrayList<String>());
    static int refreshes;
    static final Map<String, Object> prefs = new HashMap<String, Object>();
    static Path work;
    static final String PASSWORD = "testpass-not-real";
    static final String HASH = "10a894199a9adc50ff88815fd9853e19";   // the ROM's, RA game 400
    static final String UA = "SoMDual/test (JVM)";
    static final String FONT = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 .,/':-%!&?\"";

    // this game's RA addresses (WRAM offsets; 0x020000 on the battery RAM)
    static final int MAP = 0x00DC, BOY_X = 0xE002, BOY_HP = 0xE182;

    static void check(boolean ok, String what) {
        checks++;
        if (!ok) fails++;
        System.out.println((ok ? "PASS " : "FAIL ") + what);
    }

    static final Ra.Core CORE = new Ra.Core() {   // as MainActivity's raCore
        public boolean init() { return Native.raInit(); }
        public void login(byte[] u, byte[] s, boolean token) { Native.raLogin(u, s, token); }
        public void logout() { Native.raLogout(); }
        public void load(String rom) { Native.raLoad(rom); }
        public void unload() { Native.raUnload(); }
        public void reset() { Native.raReset(); }
        public void idle() { Native.raIdle(); }
        public String[] next(int ms) { return Native.raNext(ms); }
        public void reply(int id, int status, byte[] body) { Native.raReply(id, status, body); }
        public byte[] poll() { return Native.raPoll(); }
        public byte[] user() { return Native.raUser(); }
        public byte[] game() { return Native.raGame(); }
        public byte[] list() { return Native.raList(); }
        public String agentClause() { return Native.raUserAgent(); }
    };
    static final Ra.Store STORE = new Ra.Store() {
        public boolean flag(String k) { return Boolean.TRUE.equals(prefs.get(k)); }
        public void flag(String k, boolean v) { prefs.put(k, v); }
        public String str(String k) { Object v = prefs.get(k); return v instanceof String ? (String) v : null; }
        public void str(String k, String v) { if (v == null) prefs.remove(k); else prefs.put(k, v); }
    };
    static final Ra.Ui UI = new Ra.Ui() {
        public void card(String head, String title, String desc, String image) {
            cards.add(new String[] { head, title, desc, image });
            System.out.println("  card: " + head + " | " + title + " | " + desc + (image != null ? " | picture " + image : ""));
        }
        public void say(String m) { says.add(m); System.out.println("  say: " + m); }
        public void refresh() { refreshes++; }
    };

    static Ra ra;

    /** Pumps (and runs frames, `perStep` each 10 ms, 0 = none) until cond or the time is up. */
    static boolean until(BooleanSupplier cond, int ms, int perStep) throws Exception {
        long end = System.currentTimeMillis() + ms;
        while (System.currentTimeMillis() < end) {
            if (perStep > 0) frames(perStep);
            ra.pump();
            if (cond.getAsBoolean()) return true;
            Thread.sleep(10);
        }
        ra.pump();
        return cond.getAsBoolean();
    }

    static boolean hasCard(String head, String title) {
        synchronized (cards) {
            for (String[] c : cards) if (c[0].startsWith(head) && (title == null || c[1].equals(title))) return true;
        }
        return false;
    }

    static String[] lastCard() { synchronized (cards) { return cards.isEmpty() ? null : cards.get(cards.size() - 1); } }

    static String[] cardOf(String title) {
        synchronized (cards) { for (String[] c : cards) if (c[1].equals(title)) return c; }
        return null;
    }

    /** 0.34, RA's pictures: where the test keeps them, a kept one, its path as a card has it, the GETs for one. */
    static Path badges() { return work.resolve("badges"); }
    static boolean kept(String name) {
        try { Path p = badges().resolve(name); return Files.isRegularFile(p) && Ra.png(Files.readAllBytes(p)); }
        catch (Exception e) { return false; }
    }
    static String pic(String name) { return badges().resolve(name).toAbsolutePath().toString(); }
    static int gets(String path) {
        try { return count("\"get\": \"" + path + "\""); } catch (Exception e) { return -1; }
    }
    static int tmpFiles() {
        java.io.File[] fs = badges().toFile().listFiles();
        int n = 0;
        if (fs != null) for (java.io.File f : fs) if (f.getName().endsWith(".tmp")) n++;
        return n;
    }
    static final String[] KEPT = { "b_90001.png", "b_90002.png", "b_90004.png", "b_90005.png", "b_90006.png", "b_90101.png", "g_90000.png" };
    static boolean allKept() { for (String k : KEPT) if (!kept(k)) return false; return true; }

    static List<String> requests() throws Exception {
        Path p = work.resolve("requests.log");
        return Files.exists(p) ? Files.readAllLines(p, StandardCharsets.UTF_8) : new ArrayList<String>();
    }

    static int count(String... parts) throws Exception {
        int n = 0;
        for (String l : requests()) {
            boolean all = true;
            for (String s : parts) all &= l.contains(s);
            if (all) n++;
        }
        return n;
    }

    static boolean counted(int want, String... parts) {
        try { return count(parts) == want; } catch (Exception e) { return false; }
    }

    static Ra.Ach achOf(Ra.AchSet s, long id) {
        if (s != null) for (Ra.Ach a : s.list) if (a.id == id) return a;
        return null;
    }

    static String desc(Ra.Ach a) {
        return a == null ? "none" : a.id + " b" + a.bucket + " " + a.progress + " " + a.percent + "% t" + a.time + " type" + a.type;
    }

    static boolean inFont(String s) {
        for (int i = 0; i < s.length(); i++) if (FONT.indexOf(s.charAt(i)) < 0) return false;
        return true;
    }

    /** The JSON the menu page gets, kept for jvm.sh's check that it parses. */
    static void saveList(String name) throws Exception {
        Files.write(work.resolve(name), ra.achievementsJson().getBytes(StandardCharsets.UTF_8));
    }

    static void sw(String name, boolean on) throws Exception {
        Path p = work.resolve(name);
        if (on) Files.write(p, new byte[0]); else Files.deleteIfExists(p);
    }

    static String md5(Path p) throws Exception {
        byte[] d = MessageDigest.getInstance("MD5").digest(Files.readAllBytes(p));
        StringBuilder s = new StringBuilder();
        for (byte b : d) s.append(String.format("%02x", b & 255));
        return s.toString();
    }

    static byte[] w16(int v) { return new byte[] { (byte) v, (byte) (v >> 8) }; }

    public static void main(String[] a) throws Exception {
        String url = a[0];
        work = Paths.get(a[1]);
        String rom = a[2];
        // a made-up file for a ROM RetroAchievements has no set for (no game bytes in it)
        Path other = work.resolve("other.sfc");
        byte[] ob = new byte[1 << 20];
        for (int i = 0; i < ob.length; i++) ob[i] = (byte) (i * 7 + (i >> 9));
        Files.write(other, ob);
        String otherHash = md5(other);

        ra = new Ra(CORE, STORE, UI, UA);
        ra.images(badges().toFile(), url + "/");   // 0.34: pictures from the mock, never RA's
        ra.start();
        host(url);
        clock(true);   // rc_client's retries and pings count frames (60 a second)
        live(true);
        check(Ra.plainName("012345") && !Ra.plainName("../x") && !Ra.plainName("") && !Ra.plainName("a/b"), "plainName: digits yes, paths no");

        // 0. The text in the game's letters (the font has letters, digits and . , / ' : - % ! & ? ")
        String p0 = Ra.plain("Pok\u00e9mon \u2013 \u201cRing\u201d (Level 10+) \u2026 Stra\u00dfe; HP+MP");
        check(p0.equals("Pokemon - \"Ring\" - Level 10... Strasse, HP & MP"), "plain: accents, quotes, dashes, brackets, + (" + p0 + ")");
        check(Ra.plain("#1 <Boss>*  [Hard]").equals("1 Boss - Hard") && Ra.plain(null).isEmpty(), "plain: what the font hasn't left out (" + Ra.plain("#1 <Boss>*  [Hard]") + ")");
        check(inFont(p0) && inFont(Ra.plain("\u00c6sir \u00d8rb \u00bd \u2192 \u00a9 \u4e2d")), "plain: only the font's letters");
        check(md5(Paths.get(rom)).equals(HASH), "the ROM is the one the mock set is under (" + HASH + ")");

        // 1. RETROACHIEVEMENTS OFF (the default): a game starts and nothing is asked for
        check(!ra.on(), "off at first");
        ra.gameStart(rom, "SOM:1", true, "");
        frames(30);
        Thread.sleep(400);
        ra.pump();
        check(requests().isEmpty() && pending() == 0, "off: nothing sent at a game's start");
        check(cards.isEmpty(), "off: no cards");
        ra.gameOver();

        // 2. ON with no login: the game says so, nothing sent
        ra.setOn(true);
        ra.gameStart(rom, "SOM:1", true, "");
        ra.pump();
        String[] c = lastCard();
        check(hasCard("RETROACHIEVEMENTS", "Not logged in") && c != null && inFont(Ra.plain(c[2])),
                "on, no login: 'Not logged in' card, in the font (" + (c != null ? c[2] : "-") + ")");
        check(requests().isEmpty(), "on, no login: nothing sent");
        check("null".equals(ra.achievementsJson()) && Native.raList().length == 0, "no set: no list for ACHIEVEMENTS");
        check(Ra.quote("a\"b\\c\u0001\u2028").equals("\"a\\\"b\\\\c\\u0001\\u2028\""), "the page's JSON strings escaped");
        ra.gameOver();

        // 3. LOG IN with the name and password (as the dialog passes them)
        char[] pw = PASSWORD.toCharArray();
        ra.login("TestUser", pw);
        check(new String(pw).equals(new String(new char[pw.length])), "the password's chars wiped after login()");
        check(says.contains("LOGGING IN..."), "menu: LOGGING IN...");
        check(until(() -> ra.user == Ra.USER_IN, 5000, 0), "logged in");
        check(says.contains("LOGGED IN AS TESTUSER"), "menu: LOGGED IN AS TESTUSER");
        check("mocktoken123".equals(prefs.get("raToken")) && "TestUser".equals(prefs.get("raUser")), "the token and name kept");
        boolean pwKept = false;
        for (Object v : prefs.values()) pwKept |= String.valueOf(v).contains(PASSWORD);
        check(!pwKept, "the password not kept");
        check(count("\"r\": \"login2\"", "\"p\": \"" + PASSWORD + "\"") == 1, "one login2 with the password");
        String[] ui = ra.userInfo();
        check(ui != null && ui[0].equals("TestUser"), "userInfo: TestUser");

        // 4. A game: the set by rcheevos' hash of the ROM, a softcore session
        cards.clear();
        check(count("\"get\"") == 0, "no pictures asked for before a set loads");
        ra.gameStart(rom, "SOM:1", true, "");
        check(until(() -> ra.game == Ra.GAME_IN, 8000, 1), "the set loaded");
        c = lastCard();
        check(c != null && c[0].equals("RETROACHIEVEMENTS: SOFTCORE") && c[1].equals("MOCK SET (not RA's)")
                && c[2].equals("0 of 6 achievements unlocked."), "card: the set, 0 of 6, RA's warning entries not counted (" + (c != null ? String.join(" | ", c) : "-") + ")");
        check(c != null && inFont(c[0]) && inFont(Ra.plain(c[1])) && inFont(c[2]), "its words in the font");
        check(c != null && c[3] == null, "the first load's card: no picture yet");
        check(count("\"r\": \"achievementsets\"", "\"m\": \"" + HASH + "\"") == 1, "achievementsets by the ROM's hash");
        check(count("\"r\": \"startsession\"", "\"h\": \"0\"") == 1, "startsession softcore (h=0)");

        // 4a. RA's pictures (0.34): fetched once the set loads, kept, the menu drawn again
        int refreshed = refreshes;
        check(until(() -> ra.imagesBusy() == 0 && allKept(), 5000, 0), "pictures kept: six badges and the game's icon");
        check(until(() -> refreshes > refreshed, 3000, 0), "the menu drawn again once they came");
        boolean once = gets("/Images/90000.png") == 1;
        for (String b : new String[] { "90001", "90002", "90004", "90005", "90006", "90101" }) once &= gets("/Badge/" + b + ".png") == 1;
        check(once, "each asked for once, from the image host by its name (not the set's BadgeURL elsewhere)");
        check(count("\"get\"") == 7, "nothing else asked for: not the badge named \"../x\", not the warning entries' 00000 (" + count("\"get\"") + ")");
        check(count("\"get\"", "\"ua\": \"" + UA + " rcheevos/") == 7, "the pictures' User-Agent is ours");
        check(tmpFiles() == 0 && badges().toFile().list().length == 7, "only the seven files in the pictures' folder");

        // 4b. The ACHIEVEMENTS page's list: the core set's 6 and the bonus set's 1; the one past the battery RAM unsupported
        Ra.AchSet as = ra.achievements();
        check(as != null && as.title.equals("MOCK SET (not RA's)") && as.unlocked == 0 && as.total == 6 && as.points == 0
                && as.pointsTotal == 30 && as.unsupported == 1 && as.list.size() == 7,
                "list: the set, 0 of 6, 0 of 30 points, 1 unsupported, 7 listed");
        boolean allLocked = as != null;
        if (as != null) for (Ra.Ach x : as.list) allLocked &= x.time == 0 && x.bucket == (x.id == 900006 ? Ra.B_UNSUPPORTED : Ra.B_LOCKED);
        check(allLocked, "list: every one locked, 900006 unsupported");
        check(achOf(as, 900101) != null && achOf(as, 900101).points == 1, "list: the bonus set's TEST BONUS");
        Ra.Ach l1 = achOf(as, 900001), l2 = achOf(as, 900002), l3 = achOf(as, 900003);
        check(l1 != null && Math.abs(l1.rarity - 3.25f) < 0.01f && l2 != null && l2.type == Ra.T_MISSABLE
                && achOf(as, 900004).type == Ra.T_PROGRESSION, "list: the server's rarity and types");
        check(as != null && as.icon.equals("90000") && l1.badge.equals("90001") && l3.badge.equals("../x")
                && achOf(as, 900101).badge.equals("90101"), "list: the icon's and badges' names");
        String js = ra.achievementsJson(), bdir = "file://" + badges().toAbsolutePath();
        check(js.contains("\"desc\":\"20 frames with the boy's X changing - walking\"")
                && js.contains("\"desc\":\"1,000,000 GP - 24 bits at CC6A\""), "the page's JSON: the text in the game's letters");
        check(js.contains("\"icon\":\"" + bdir + "/g_90000.png\"") && js.contains("\"badge\":\"" + bdir + "/b_90001.png\"")
                && js.contains("\"badge\":\"" + bdir + "/b_90101.png\"") && js.contains("\"badge\":\"\""),
                "the page's JSON: the kept pictures as file:// URLs, none for \"../x\"");
        check(achOf(as, 101000001) == null && achOf(as, 101000002) == null && !js.contains("Warning") && !js.contains("emulator"),
                "RA's warning entries (by ID, and by title) not on the list or the page");
        saveList("list_loaded.json");

        // 5. An unlock: on a map with the boy's HP 1-9
        poke(MAP, w16(3));
        poke(BOY_HP, w16(5));
        check(until(() -> hasCard("ACHIEVEMENT UNLOCKED", "TEST LOW HP"), 5000, 1), "unlock card: TEST LOW HP");
        c = cardOf("TEST LOW HP");
        check(c != null && c[0].equals("ACHIEVEMENT UNLOCKED: 5 POINTS") && c[2].equals("the boy's HP 1-9 on a map"), "its head and description");
        check(c != null && pic("b_90002.png").equals(c[3]), "its card shows its badge, kept");
        check(until(() -> counted(1, "\"r\": \"awardachievement\"", "\"a\": \"900002\"", "\"h\": \"0\"", "\"answer\": 200"), 5000, 0),
                "award 900002 sent softcore, answered");
        poke(BOY_HP, w16(100));
        // the bonus set's one, 30 frames on a map: its card, and the bonus set complete
        check(until(() -> hasCard("ACHIEVEMENT UNLOCKED", "TEST BONUS"), 5000, 1), "unlock card: TEST BONUS (the bonus set)");
        c = cardOf("TEST BONUS");
        check(c != null && c[0].equals("ACHIEVEMENT UNLOCKED: 1 POINT"), "one point: POINT");
        // rc_client raises it at a frame once the server's answer says none of that set is left
        check(until(() -> hasCard("RETROACHIEVEMENTS", "Bonus set complete"), 5000, 1), "card: Bonus set complete");
        check(pic("b_90101.png").equals(cardOf("TEST BONUS")[3]) && pic("g_90000.png").equals(cardOf("Bonus set complete")[3]),
                "TEST BONUS's card has its badge, the bonus set's the game's icon");
        check(!hasCard("RETROACHIEVEMENTS", "Set complete"), "the core set not complete");
        as = ra.achievements();
        Ra.Ach a2 = achOf(as, 900002), a4 = achOf(as, 900004);
        long now = System.currentTimeMillis() / 1000;
        check(a2 != null && a2.bucket == Ra.B_RECENT && Math.abs(a2.time - now) < 120, "list: TEST LOW HP recently unlocked, now (" + desc(a2) + ")");
        check(as != null && as.unlocked == 1 && as.points == 5, "list: 1 of 6 (the bonus set's not counted), 5 points");
        check(a4 != null && a4.bucket == Ra.B_LOCKED && a4.progress.matches("\\d+/600"), "list: TEST 600 FRAMES counting (" + desc(a4) + ")");
        boolean almost = false;
        for (int i = 0; i < 80 && !almost; i++) {
            frames(10);
            ra.pump();
            Ra.Ach x = achOf(ra.achievements(), 900004);
            almost = x != null && x.percent >= 80;
        }
        a4 = achOf(ra.achievements(), 900004);
        check(almost && a4.bucket == Ra.B_ALMOST && a4.progress.matches("4[89]\\d/600") && a4.percent < 85,
                "list: TEST 600 FRAMES almost there (" + desc(a4) + ")");
        saveList("list_almost.json");

        // 6. Offline: TEST 600 FRAMES unlocks with the server gone; the card at once, Offline, then Back online
        sw("offline", true);
        check(until(() -> hasCard("ACHIEVEMENT UNLOCKED", "TEST 600 FRAMES"), 20000, 10), "unlock card offline: TEST 600 FRAMES");
        check(pic("b_90004.png").equals(cardOf("TEST 600 FRAMES")[3]), "its card shows its badge, kept (offline: nothing fetched)");
        check(until(() -> hasCard("RETROACHIEVEMENTS", "Offline"), 30000, 10), "card: Offline");
        check(count("\"a\": \"900004\"", "\"answer\": \"dropped\"") >= 2, "the award tried and dropped (" + count("\"a\": \"900004\"", "dropped") + "x)");
        sw("offline", false);
        check(until(() -> hasCard("RETROACHIEVEMENTS", "Back online"), 30000, 10), "card: Back online");
        check(count("\"a\": \"900004\"", "\"h\": \"0\"", "\"answer\": 200") == 1, "award 900004 through once");
        String[] gi = ra.gameInfo();
        check(gi != null && gi[0].equals("MOCK SET (not RA's)") && gi[1].equals("2") && gi[2].equals("6"), "gameInfo: 2 of 6");
        as = ra.achievements();
        check(as != null && as.unlocked == 2 && as.points == 10 && achOf(as, 900004).bucket == Ra.B_RECENT
                && achOf(as, 900004).progress.isEmpty(), "list: 2 of 6, TEST 600 FRAMES recently unlocked (" + desc(achOf(as, 900004)) + ")");
        // by now RA's warning entries have unlocked themselves (300 and 360 frames) and their unlocks went to the
        // server as rc_client sends them, but no card, and the counts above are the set's own
        check(until(() -> counted(1, "\"r\": \"awardachievement\"", "\"a\": \"101000001\"", "\"answer\": 200")
                && counted(1, "\"r\": \"awardachievement\"", "\"a\": \"101000002\"", "\"answer\": 200"), 5000, 0),
                "the warning entries unlocked, their awards sent as rc_client does");
        boolean warnCard = false;
        synchronized (cards) { for (String[] x : cards) warnCard |= String.valueOf(x[1]).startsWith("Warning") || String.valueOf(x[2]).contains("emulator"); }
        as = ra.achievements();
        check(!warnCard && as.total == 6 && as.unlocked == 2 && as.list.size() == 7 && as.pointsTotal == 30,
                "no card for them, still 2 of 6, 7 listed, 30 points");

        // 7. START OVER on the same ROM: progress reset, the set not fetched again
        ra.gameOver();
        int sets = count("\"r\": \"achievementsets\"");
        ra.gameStart(rom, "SOM:1", true, "");
        ra.pump();
        check(ra.game == Ra.GAME_IN && count("\"r\": \"achievementsets\"") == sets, "same ROM: no new fetch");

        // 8. CONTINUE: a state's progress (the .ra beside it) put back before the set has come. TEST WALK at 10 of its
        // 20 frames; the set put away (as a new start of the app); the state's progress loaded first, then the set
        for (int i = 1; i <= 10; i++) { poke(BOY_X, w16(i)); frames(1); }
        ra.pump();
        byte[] prog = progressSave();
        check(prog != null && prog.length > 0, "progress taken for a state (" + (prog != null ? prog.length : 0) + " bytes)");
        ra.setOn(false);
        check(ra.game == Ra.GAME_NONE && Native.raList().length == 0, "the set put away");
        check(progressLoad(prog), "a state's progress with no set yet: kept for the set");
        cards.clear();
        ra.setOn(true);
        check(until(() -> ra.game == Ra.GAME_IN, 8000, 0), "the set loaded again");
        c = lastCard();
        check(c != null && c[2].equals("2 of 6 achievements unlocked."), "card: 2 of 6 (the server's unlocks)");
        int walked = 0;
        while (walked < 30 && !hasCard("ACHIEVEMENT UNLOCKED", "TEST WALK")) {
            walked++;
            poke(BOY_X, w16(10 + walked));
            frames(1);
            ra.pump();
        }
        check(walked >= 9 && walked <= 11, "TEST WALK counted on from 10: unlocked after " + walked + " more frames (20 without)");

        // 9. A ROM RetroAchievements has no set for: the app's hint
        ra.gameOver();
        cards.clear();
        ra.gameStart(other.toString(), "OTHER:1", false, "HINT FOR OTHER");
        check(until(() -> ra.game == Ra.GAME_NO_SET, 8000, 1), "another ROM: no set");
        c = lastCard();
        check(c != null && c[1].equals("No achievements for this ROM") && c[2].equals("HINT FOR OTHER"), "card: no set, the hint");
        check(count("\"m\": \"" + otherHash + "\"") == 1, "achievementsets by its hash");
        check("null".equals(ra.achievementsJson()) && Native.raList().length == 0, "no list (the set put away)");
        ra.resumed();
        ra.pump();
        Thread.sleep(300);
        check(count("\"m\": \"" + otherHash + "\"") == 1, "not asked again after the menu");

        // 10. The ROM again with the set's fetch failing (offline): a card, then asked again after the menu. 0.34: one
        // badge gone from the folder and the image host answering a page that isn't a PNG
        ra.gameOver();
        cards.clear();
        check(gets("/Badge/90001.png") == 1, "the set's second load (CONTINUE) asked for no picture again");
        Files.delete(badges().resolve("b_90001.png"));
        sw("imagesbad", true);
        sw("offline_sets", true);
        ra.gameStart(rom, "SOM:2", false, "");
        check(until(() -> ra.game == Ra.GAME_FAILED, 8000, 1), "fetch dropped: failed");
        check(hasCard("RETROACHIEVEMENTS", "Could not load the achievements"), "card: could not load");
        sw("offline_sets", false);
        ra.resumed();
        check(until(() -> ra.game == Ra.GAME_IN, 8000, 1), "after the menu: loaded");
        check(lastCard() != null && lastCard()[2].equals("3 of 6 achievements unlocked."), "card: 3 of 6 (the server's unlocks)");
        as = ra.achievements();
        boolean server = as != null;
        for (long id : new long[] { 900001, 900002, 900004, 900101 }) {
            Ra.Ach x = achOf(as, id);
            server &= x != null && x.bucket == Ra.B_UNLOCKED && x.time == 1767268800L;
        }
        check(server, "list after a refetch: the server's four unlocks at its time (" + desc(achOf(as, 900001)) + ")");
        check(as != null && as.list.get(0).bucket == Ra.B_LOCKED, "list: the locked ones first");
        // the set's card now has the game's icon; only the missing badge asked for again, and not a PNG: not kept
        String[] c10 = lastCard();
        check(c10 != null && pic("g_90000.png").equals(c10[3]), "the set's card shows the game's icon, kept the first time");
        check(until(() -> ra.imagesBusy() == 0 && gets("/Badge/90001.png") == 2, 5000, 0) && !kept("b_90001.png") && tmpFiles() == 0,
                "the missing badge asked for at the load; an answer that isn't a PNG not kept");
        check(gets("/Badge/90002.png") == 1 && gets("/Images/90000.png") == 1, "the kept ones not asked for again");
        saveList("list_refetch.json");
        sw("imagesbad", false);
        ra.achievementsJson();   // the page opened within a minute of the failure: not asked again
        Thread.sleep(300);
        check(gets("/Badge/90001.png") == 2, "not asked again within a minute of failing");
        Ra.imageRetryMs = 0;     // ... and after it
        ra.achievementsJson();
        check(until(() -> ra.imagesBusy() == 0 && kept("b_90001.png"), 5000, 0) && gets("/Badge/90001.png") == 3,
                "asked again when the page opens later: kept");
        check(ra.achievementsJson().contains("\"badge\":\"" + bdir + "/b_90001.png\""), "and on the page");
        Ra.imageRetryMs = 60000;

        // 11. The app started again: the token logs in (no password sent)
        ra.gameOver();
        int pwLogins = count(PASSWORD);
        ra = new Ra(CORE, STORE, UI, UA);
        ra.start();
        check(until(() -> ra.user == Ra.USER_IN, 5000, 0), "token login at start");
        check(count("\"r\": \"login2\"", "\"t\": \"mocktoken123\"") == 1 && count(PASSWORD) == pwLogins, "login2 by token, no password");

        // 12. The token refused (expired): forgotten, the player asked to log in again
        sw("badtoken", true);
        says.clear();
        ra = new Ra(CORE, STORE, UI, UA);
        ra.start();
        check(until(() -> ra.user != Ra.USER_LOGGING_IN, 5000, 0) && ra.user == Ra.USER_NONE, "expired token: logged out");
        check(prefs.get("raToken") == null, "expired token: forgotten");
        check(!says.isEmpty() && says.get(says.size() - 1).contains("LOG IN AGAIN"), "menu: LOG IN AGAIN");
        sw("badtoken", false);

        // 13. LOG OUT
        ra.login("TestUser", PASSWORD.toCharArray());
        check(until(() -> ra.user == Ra.USER_IN, 5000, 0), "logged in again");
        ra.logout();
        check(ra.user == Ra.USER_NONE && prefs.get("raToken") == null && prefs.get("raUser") == null, "LOG OUT: nothing kept");
        check(says.get(says.size() - 1).equals("LOGGED OUT"), "menu: LOGGED OUT");

        // 14. Ra.send itself: statuses, no answer, nowhere to connect
        int[] st = new int[1];
        byte[] b = Ra.send(url + "/nothing", "r=x", null, "SoMDual/test", st);
        check(st[0] == 404 && b != null && new String(b, StandardCharsets.UTF_8).contains("no such page"), "send: 404 and its body");
        sw("status503", true);
        Ra.send(url + "/dorequest.php", "r=ping", null, "SoMDual/test", st);
        check(st[0] == 503, "send: 503");
        sw("status503", false);
        sw("offline", true);
        b = Ra.send(url + "/dorequest.php", "r=ping", null, "SoMDual/test", st);
        check(st[0] == -2 && b == null, "send: dropped = -2");
        sw("offline", false);
        b = Ra.send("http://127.0.0.1:1/dorequest.php", "r=ping", null, "SoMDual/test", st);
        check(st[0] == -2 && b == null, "send: refused = -2");

        // 15. Over everything sent
        List<String> all = requests();
        int h1 = 0, badUa = 0, pwElsewhere = 0, ctype = 0, getsElsewhere = 0, tokenInGets = 0;
        for (String l : all) {
            if (l.contains("\"h\": \"1\"")) h1++;
            if ((l.contains("\"r\": \"") || l.contains("\"get\"")) && !l.contains("\"ua\": \"" + UA + " rcheevos/")
                    && !l.contains("\"ua\": \"SoMDual/test\"")) badUa++;
            if (l.contains(PASSWORD) && !l.contains("\"r\": \"login2\"")) pwElsewhere++;
            if (l.contains("\"r\": \"") && !l.contains("\"ctype\": \"application/x-www-form-urlencoded")) ctype++;
            if (l.contains("\"get\"") && !l.matches(".*\"get\": \"/(Badge|Images)/[0-9]+\\.png\".*")) getsElsewhere++;
            if (l.contains("\"get\"") && l.contains("mocktoken")) tokenInGets++;
        }
        check(h1 == 0, "no request asks for hardcore (h=1) (" + all.size() + " requests)");
        check(badUa == 0, "every request's User-Agent is ours with rcheevos' clause, the pictures' too");
        check(pwElsewhere == 0, "the password only in login2");
        check(ctype == 0, "every request form-encoded");
        check(getsElsewhere == 0 && tokenInGets == 0, "pictures: only /Badge/ and /Images/ by plain names, no token");

        System.out.println(fails == 0 ? "ALL PASS (" + checks + " checks)" : fails + " of " + checks + " FAILED");
        System.exit(fails == 0 ? 0 : 1);
    }
}
