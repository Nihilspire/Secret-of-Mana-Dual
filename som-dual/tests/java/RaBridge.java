import com.jack.somlink.RetroArch;
import java.io.BufferedReader;
import java.io.InputStreamReader;
import java.io.PrintStream;

/**
 * The Link app's own RetroArch transport (som-link/linkapp/.../RetroArch.java, plain Java) for the page tests on the PC:
 * page_live_server.py (java=True) starts this with the port of its stand-in RetroArch and hands it the page's calls, a
 * line each on stdin, as the Link's LinkBridge does (MainActivity.Bridge: read, setPace, setHot, setCold, status, send):
 *   R csv      -> ra.read(csv)           S        -> ra.status()
 *   H csv      ra.setHot(csv)            C csv    ra.setCold(csv)
 *   P hot full ra.setPace(hot, full)     X cmd    ra.send(cmd) (the bridge's filter as the app's)
 *   T host port ra.setTarget             Q        quit
 * Every line gets one line back ("" for the setters).
 */
public final class RaBridge {
    public static void main(String[] a) throws Exception {
        RetroArch ra = new RetroArch();
        ra.setTarget("127.0.0.1", Integer.parseInt(a[0]));
        ra.start();
        BufferedReader in = new BufferedReader(new InputStreamReader(System.in, "US-ASCII"));
        PrintStream out = new PrintStream(System.out, false, "US-ASCII");
        String line;
        while ((line = in.readLine()) != null) {
            String arg = line.length() > 2 ? line.substring(2) : "";
            String r = "";
            switch (line.isEmpty() ? ' ' : line.charAt(0)) {
                case 'R': r = ra.read(arg); break;
                case 'S': r = ra.status(); break;
                case 'H': ra.setHot(arg); break;
                case 'C': ra.setCold(arg); break;
                case 'P': { String[] p = arg.split(" "); ra.setPace(Integer.parseInt(p[0]), Integer.parseInt(p[1])); break; }
                case 'X': if (arg.matches("[A-Z_]+( [0-9]+)?")) ra.send(arg); break;
                case 'T': { String[] p = arg.split(" "); ra.setTarget(p[0], Integer.parseInt(p[1])); break; }
                case 'Q': ra.stop(); out.println(""); out.flush(); return;
                default: break;
            }
            out.println(r);
            out.flush();
        }
        ra.stop();
    }
}
