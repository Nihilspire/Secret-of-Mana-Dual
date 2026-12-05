/* hints.js - the "where next" steps (som-link/STORY-FLAGS.md has the research).
 * Each step is done when event flag $7E:CF00 + f reaches v (the low nibble). The page shows the first step not done:
 *   at    where the story goes on, for the hint's first page (our words)
 *   line  what to do, for its second page (our words; no game text)
 *   to    the map or maps where the step's flag changes (from the event scripts, som-dual/tools/re/eventflags.py): the MAP
 *         tab's arrow points along the door route to the nearest of them (hint.js)
 * Checked: tools/re/story_steps.py (the step at all 55 save points agrees with each save's note, and never goes back) and
 * tools/re/hintroute.py (the routes from each point). The lines are drafts until checked in play.
 * Steps 1-5 (since Link 0.4 / Dual 0.6) are the opening, before the first save point, from flag 10's events:
 *   0 -> 1 the sword (the river room's record); 3 -> 5 walking up to the elder outside his house (a touch, not a talk;
 *   the scene ends in the pit, 6); 7 then 9 the pit's monster beaten; A the elder's own talk on entering his house; B the
 *   old man on the path south. 5, 9, A and B were played on the desktop driver (tests/hint_live.py's opening states).
 *   Until then step 1 was "10 >= B": "speak to the elder" from a new game on, and still shown after his talk (A).
 * Steps 6-43 were checked the same way (Link 0.5 / Dual 0.7): at each save point each step's flag was played forward
 * through the event scripts (who moves it next, on which map), and where the done value is set somewhere the step didn't
 * say, it was split or moved: Watts, the caves, back to Watts (14, 0E); the castle, then its library (17); the ruins, then
 * the king (12); back to the Water Palace before the cannon (1E); the cave past Matango, then deeper (24); the Ice Palace's
 * boss room (26); the tower's and the Moon Palace's seed rooms (AC, AE); the Moon Palace's way in (3B: the void room);
 * Joch, then his test (3F); the Pure Land's tree (46: map 235). STORY-FLAGS.md, "Steps 6-43".
 * Link 0.15 / Dual 0.19: the hint playtest's table (..\Secret of Mana - hint playtest 2026-12-03.md, a bot playing only
 * by the hints), 44 steps: Pandora's step names its throne room (the old 7, which never showed, folded in); Watts asks
 * 100 GP; the village is three steps (the stage, the chief, out to the cave); back at the Water Palace, two (the lower
 * rooms, then the seed before Luka: her talk wants 90 at 0-1, the seed sets 1); the old "back to Matango" step, which never
 * showed (the palace sets 24 to F), is named in the next line; clearer lines for seven short ones.
 * Link 0.23 / Dual 0.30 (the cleanup pass; the user: "clarity of hints"): 36 lines said as what to do ("Go to the Grand
 * Palace." for "The Grand Palace.", "Go to Kakkara and find the Sandship." for "Kakkara and the Sandship."), with the same
 * places and order; "the Lofty Mountains" for 39-40's "at". No f, v or to changed.
 * The JSON between the markers is read by those tools: keep it plain JSON.
 */
(function () {
  'use strict';
  window.SOM = window.SOM || {};
  window.SOM.HINTS = /*JSON*/[
    {"n": 1, "f": "10", "v": "1", "at": "the river", "line": "Pull the sword out of the rock in the river.", "to": [128]},
    {"n": 2, "f": "10", "v": "5", "at": "Potos", "line": "Go home to Potos. The elder is outside his house.", "to": [131]},
    {"n": 3, "f": "10", "v": "7", "at": "the pit under Potos", "line": "Beat the monster in the pit.", "to": [260]},
    {"n": 4, "f": "10", "v": "A", "at": "the elder's house", "line": "Go into the elder's house.", "to": [258]},
    {"n": 5, "f": "10", "v": "B", "at": "Potos", "line": "Talk to the old man on the path south of the village.", "to": [131]},
    {"n": 6, "f": "11", "v": "B", "at": "the Water Palace", "line": "Find the Water Palace, past the forest east of Potos. Talk to the woman inside and agree to help.", "to": [139]},
    {"n": 7, "f": "13", "v": "5", "at": "Pandora's castle", "line": "Head for Pandora and go up to the castle's throne room.", "to": [266]},
    {"n": 8, "f": "5F", "v": "3", "at": "the Haunted Forest", "line": "Search the Haunted Forest, past the woods outside the Water Palace.", "to": [30]},
    {"n": 9, "f": "14", "v": "2", "at": "the dwarves' village", "line": "Go to the dwarves' village under Gaia's Navel and see Watts about an axe. Bring at least 100 GP.", "to": [294]},
    {"n": 10, "f": "15", "v": "4", "at": "the dwarves' village", "line": "In the dwarves' village, go and watch the show on the stage.", "to": [297]},
    {"n": 11, "f": "15", "v": "5", "at": "the dwarves' village", "line": "Now see the chief in his house.", "to": [296]},
    {"n": 12, "f": "0E", "v": "1", "at": "the cave past the dwarves' village", "line": "Go back out through the village to the cave beyond it.", "to": [290, 287]},
    {"n": 13, "f": "14", "v": "7", "at": "Watts' shop", "line": "Go back to Watts for the axe.", "to": [294]},
    {"n": 14, "f": "17", "v": "6", "at": "Elinee's castle", "line": "Go to Elinee's castle, past the Haunted Forest.", "to": [309]},
    {"n": 15, "f": "17", "v": "7", "at": "Elinee's castle", "line": "Go back to the castle's library.", "to": [306]},
    {"n": 16, "f": "A9", "v": "2", "at": "the Water Palace", "line": "Go back to the Water Palace, then on to Undine's cave.", "to": [278]},
    {"n": 17, "f": "18", "v": "8", "at": "the Earth Palace", "line": "Go through Gaia's Navel to the Earth Palace.", "to": [276]},
    {"n": 18, "f": "12", "v": "9", "at": "the ruins south of Pandora", "line": "Explore the ruins south of Pandora.", "to": [167]},
    {"n": 19, "f": "12", "v": "A", "at": "Pandora's castle", "line": "Go back to the king in Pandora's castle.", "to": [283]},
    {"n": 20, "f": "1B", "v": "5", "at": "Gaia's Navel", "line": "Get the stolen Water Seed back, under Gaia's Navel.", "to": [317]},
    {"n": 21, "f": "1E", "v": "5", "at": "the Water Palace", "line": "Go back to the Water Palace: something waits in its lower rooms.", "to": [143]},
    {"n": 22, "f": "1E", "v": "7", "at": "the Water Palace", "line": "Touch the Mana Seed, then talk to Luka.", "to": [139]},
    {"n": 23, "f": "1E", "v": "8", "at": "the cannon", "line": "Find the man with the cannon near Potos and fly out of the region.", "to": [159]},
    {"n": 24, "f": "21", "v": "5", "at": "the Upper Land", "line": "In the Upper Land, help the Moogles, then go to the Wind Palace.", "to": [273]},
    {"n": 25, "f": "24", "v": "6", "at": "Matango", "line": "Go to Matango, then the cave beyond it.", "to": [325]},
    {"n": 26, "f": "24", "v": "8", "at": "the cave beyond Matango", "line": "Go deeper into the cave.", "to": [134]},
    {"n": 27, "f": "AA", "v": "2", "at": "the Ice Country", "line": "In the Ice Country, find the warm place in the snow.", "to": [194]},
    {"n": 28, "f": "26", "v": "6", "at": "the Ice Palace", "line": "Go to the Ice Palace, north of the tropics, and on to its throne room.", "to": [363, 364]},
    {"n": 29, "f": "28", "v": "E", "at": "Kakkara", "line": "Go to Kakkara and find the Sandship.", "to": [91]},
    {"n": 30, "f": "2C", "v": "3", "at": "the Fire Palace", "line": "From Kakkara, go on to the Fire Palace.", "to": [347]},
    {"n": 31, "f": "2D", "v": "8", "at": "the Empire", "line": "In the Empire, go to Southtown, then Northtown, then the ruins.", "to": [408]},
    {"n": 32, "f": "35", "v": "8", "at": "Northtown", "line": "In Northtown, find the resistance, then go to the palace.", "to": [100]},
    {"n": 33, "f": "AD", "v": "2", "at": "the Palace of Darkness", "line": "Fly back to Matango, then on to Mandala and the Palace of Darkness.", "to": [375]},
    {"n": 34, "f": "37", "v": "7", "at": "Gold City", "line": "Go to Gold City, and on to its tower.", "to": [119]},
    {"n": 35, "f": "AC", "v": "2", "at": "Gold City's tower", "line": "Find the tower's Mana Seed room.", "to": [120]},
    {"n": 36, "f": "3B", "v": "2", "at": "the Moon Palace", "line": "Go to the Moon Palace. Its way in is on the Sea of Wonders.", "to": [35]},
    {"n": 37, "f": "AE", "v": "2", "at": "the Moon Palace", "line": "Inside the Moon Palace, find its Mana Seed room.", "to": [351]},
    {"n": 38, "f": "3C", "v": "6", "at": "Tasnica", "line": "Go to Tasnica and see its king.", "to": [51]},
    {"n": 39, "f": "3F", "v": "1", "at": "the Lofty Mountains", "line": "In the Lofty Mountains, find Joch in his cave.", "to": [18]},
    {"n": 40, "f": "3F", "v": "6", "at": "the Lofty Mountains", "line": "Pass Joch's test, further into the mountains.", "to": [72]},
    {"n": 41, "f": "42", "v": "6", "at": "the sunken continent", "line": "Search the sunken continent and its Mana Palace.", "to": [42]},
    {"n": 42, "f": "44", "v": "9", "at": "the Grand Palace", "line": "Go to the Grand Palace.", "to": [418]},
    {"n": 43, "f": "46", "v": "8", "at": "the Pure Land", "line": "Cross the Pure Land to the Mana Tree.", "to": [235]},
    {"n": 44, "f": "4E", "v": "8", "at": "the Mana Fortress", "line": "Go into the Mana Fortress.", "to": [246]}
  ]/*END*/;
})();
