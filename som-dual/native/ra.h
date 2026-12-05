/* Secret of Mana Dual: RetroAchievements, softcore only (ra.c), from 0.33. rajni.c gives it to Java (Native.ra*);
 * tests/ra/ra.sh runs it on the PC against a mock server. */
#ifndef SOM_RA_H
#define SOM_RA_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

/* Our own events, past rc_client's (RC_CLIENT_EVENT_*, 1-19). */
#define SOM_RA_EV_LOGIN 100   /* id: 0 or rc_client's error; title: the user's name or the error */
#define SOM_RA_EV_LOAD  101   /* id: 0 or the error; points: game id; title: the game or the error;
                                 description: "unlocked/total" */

typedef struct {
    unsigned id;
    const char *url;          /* valid until som_ra_reply(id, ...) */
    const char *post;         /* NULL for a GET */
    const char *content_type; /* NULL: application/x-www-form-urlencoded */
} som_ra_request_t;

int som_ra_init(void);                       /* the client, softcore. 1 = ready */
void som_ra_set_host(const char *host);      /* NULL or "": RetroAchievements.org (the test's mock only) */
void som_ra_login(const char *user, const char *secret, int is_token);
void som_ra_logout(void);
void som_ra_load_game(const char *rom_path); /* hashes the ROM (rcheevos' own SNES hash), then loads its set */
void som_ra_unload_game(void);
void som_ra_live(int live);                  /* 1: a game is loaded and its memory may be read; 0 before som_unload */
void som_ra_reset(void);                     /* a new game started without a state: progress starts again */
void som_ra_idle(void);                      /* while paused: pings and retries */

/* Once after every som_run(), on the emulation thread (fast-forward and rewind frames too). */
void som_ra_frame(void);

/* Progress beside a save state: the host keeps these bytes with the state and gives them back when it loads it
 * (none: every achievement's progress starts again, as for a state from before RA). 0 size: nothing to keep. */
size_t som_ra_progress_size(void);
int som_ra_progress_save(uint8_t *buf, size_t n);         /* 1 = OK */
int som_ra_progress_load(const uint8_t *buf, size_t n);   /* buf NULL: none; 1 = OK */

/* The network: the host takes each request, does it, and answers it. */
int som_ra_next_request(som_ra_request_t *out, int wait_ms);   /* 1 = a request in out */
void som_ra_reply(unsigned id, int http_status, const char *body, size_t len);
int som_ra_pending(void);                    /* requests not yet answered */

/* Events for the host's messages: "type\x1fid\x1fpoints\x1ftitle\x1fdescription\x1fframe\x1fbadge". 0 = none
 * waiting. badge (0.34): the achievement's badge name on RA; for the set's load the game's icon name, for a bonus set
 * complete that set's icon name; else "". RA's own "Warning: Unknown Emulator" entry gives no event (0.34). */
int som_ra_poll_event(char *out, size_t size);

size_t som_ra_user(char *out, size_t size);   /* "user\x1ftoken\x1fsoftcore score" or "" */
size_t som_ra_game(char *out, size_t size);   /* "game id\x1ftitle\x1funlocked\x1ftotal\x1fhash" or "" */
/* The ACHIEVEMENTS page (Portrait of Ruin Dual 0.29's list): the set's whole list, grouped as rc_client groups it
 * for a player (active challenges, recently unlocked, almost there, not yet sent, locked, unsupported, unlocked).
 * malloc'd, the caller frees; NULL when no set is loaded. Records split by \x1e, fields by \x1f (control characters
 * in RA's text become spaces):
 *   the set:  "title\x1funlocked\x1ftotal\x1fpoints unlocked\x1fpoints in all\x1funsupported\x1ficon"
 *   then one per achievement, in the list's order:
 *             "bucket\x1fid\x1fpoints\x1ftitle\x1fdescription\x1fprogress\x1fpercent\x1funlock time\x1ftype\x1frarity\x1fbadge"
 *   bucket: RC_CLIENT_ACHIEVEMENT_BUCKET_*; progress: "12/600" for a counted one, else ""; percent: 0-100;
 *   unlock time: Unix seconds, 0 = locked; type: RC_CLIENT_ACHIEVEMENT_TYPE_* (1 missable, 2 progression, 3 win);
 *   rarity: the share of RA's players who have it (softcore), 0 if the server didn't say; icon, badge (0.34): the
 *   picture names on RA. RA's warning entry (Portrait of Ruin Dual 0.30's filter, 0.34 here) is left out of the
 *   list and every count, and som_ra_game's and the load event's counts. */
char *som_ra_list(size_t *len);
size_t som_ra_user_agent_clause(char *out, size_t size);   /* "rcheevos/12.3" */
void som_ra_frame_clock(int on);             /* tests: rc_client's clock counts frames (60 a second) */

#ifdef __cplusplus
}
#endif
#endif
