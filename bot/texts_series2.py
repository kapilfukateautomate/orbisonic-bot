"""Titles, descriptions and search words for the series-2 event videos (owner, 11 Dec 2026).
Our own wording only; every claim checked (dates and names in the comments)."""

S2_TITLES = {
    "doubling_race": ["Doubling Gates: 1 Ball To {final:,} Balls",
                      "Exponential Growth: 20 Gates, A Million Balls",
                      "Why Doubling 20 Times Passes A Million"],
    "gate_maze": ["Order Of Operations: Same Gates, New Winner",
                  "Math Race: Same Gates, Different Order",
                  "Add Then Multiply, Or Multiply Then Add?"],
    "color_race": ["Color Race: 3 Balls, {final} Spinning Rings",
                   "Which Color Escapes The Rings First?",
                   "Chaos Race: Tiny Difference, New Winner"],
    "melody_escape": ["Bouncing Ball Plays A Famous Song: Name It?",
                      "Guess The Song: Every Bounce Is A Note",
                      "Ball Escapes {final} Rings Playing A Classic"],
    "shape_cages": ["Ball Escapes {final} Spinning Shapes",
                    "Can The Ball Escape The Spinning Shapes?",
                    "Spinning Shapes Escape: Every Run Is New"],
    "escape_clone": ["Every Escape Makes A Twin: {final:,} Balls?",
                     "Escape And Clone: One Ball Becomes A Swarm",
                     "Doubling Balls Escape Spinning Rings"],
    "polygon_flips": ["Gosper Island: {final:,} Hexagons Flip Out",
                      "Hexagon Fractal: Every Flip Leaves A Copy",
                      "Seven Hexagons Fit In One: Fractal Island"],
    "koch_snowflake": ["Koch Snowflake: Infinite Edge, Finite Area",
                       "Koch Snowflake: {final:,} Sides From A Triangle",
                       "Fractal Snowflake With An Endless Edge"],
    "sierpinski_carpet": ["Sierpinski Carpet: {final:,} Holes, One Piece",
                          "Sierpinski Carpet: Cut The Middle Forever",
                          "Fractal Carpet With Almost No Area"],
    "dragon_fold": ["Dragon Curve From {final:,} Paper Pieces",
                    "Dragon Curve: Fold A Paper Strip And Unfold",
                    "Paper Folding Fractal: The Dragon Curve"],
    "pythagoras_tree": ["Pythagoras Tree: {final:,} Squares Grow",
                        "Pythagoras Tree: Every Level, Same Area",
                        "Fractal Tree Made Only Of Squares"],
    "hilbert_line": ["Hilbert Curve: One Line Fills A Square",
                     "Hilbert Curve: {final:,} Cells, One Line",
                     "Space-Filling Curve: One Line, Every Cell"],
    "pi_blocks": ["Colliding Blocks Count Pi: {final:,} Hits",
                  "Why Two Colliding Blocks Compute Pi",
                  "Pi From Physics: Two Blocks And A Wall"],
    "caustic_cup": ["Coffee Cup Caustic: Light Draws A Nephroid",
                    "Light In A Round Mirror Draws This",
                    "Caustic Curve: {final} Light Rays In A Cup"],
    "newton_cradle": ["Newton's Cradle: How Many Balls Fly Out?",
                      "Newton's Cradle: Momentum And Energy",
                      "Why Newton's Cradle Always Matches"],
    "collatz_coral": ["Collatz Conjecture: {final:,} Numbers Back To 1",
                      "Collatz Coral: The Unsolved 3n+1 Problem",
                      "3n+1 Problem: Does Every Number Reach 1?"],
    "ulam_primes": ["Ulam Spiral: {final:,} Primes Form Lines",
                    "Prime Number Spiral: Hidden Diagonals",
                    "Why Primes Line Up In The Ulam Spiral"],
    "langtons_ant": ["Langton's Ant: Chaos, Then A Highway",
                     "Langton's Ant: {final:,} Steps Of One Rule",
                     "One Ant, One Rule: Chaos To Order"],
    "ring_tunnel": ["One Ball vs {final:,} {shapes}: Guess The Tune",
                    "{final:,} {shapes}, One Ball, One Hidden Song",
                    "{shape} Breaker: Every Bounce Plays A Note"],
    # the owner's own designs (briefs, 19 Dec 2026)
    "ring_countdown": ["Can It Escape {final:,} Rings?",
                       "{final:,} Rings Left: Can The Ball Escape?",
                       "One Ball vs {final:,} Spinning Rings"],
    "tune_rings": ["Can You Name This Tune? {final:,} Rings",
                   "{final:,} Rings, One Ball: Name The Tune",
                   "Name This Tune Before The Ball Escapes"],
}

S2_DESCRIPTIONS = {
    "doubling_race": (
        "Headphones on. One ball falls through 20 gates, and every gate turns each ball into two. "
        "Doubling feels slow at first: 2, 4, 8, 16. But 10 gates already make 1,024 balls, and "
        "20 gates make 2^20 = 1,048,576. That is exponential growth."),
    "gate_maze": (
        "Headphones on. Three columns start with one ball each and pass through the same gates, only "
        "in a different order. Adding before multiplying lets the multiplying gates work on a bigger "
        "number, so the order of the very same steps changes the result."),
    "color_race": (
        "Headphones on. Three balls start at the same point inside the same spinning rings, thrown "
        "in slightly different directions. They never touch each other; under gravity their paths "
        "soon split apart completely, so the winner is decided by tiny differences at the start."),
    "melody_escape": (
        "Headphones on. A ball bounces under gravity inside spinning rings, losing no energy, and "
        "every bounce plays the next note of a well-known public-domain tune. When it slips through "
        "a gap, that ring fades away. Did you recognise the song before the end?"),
    "shape_cages": (
        "Headphones on. A ball bounces inside nested spinning shapes, from a few sides up to many, "
        "each with one gap. Flat sides and sharp corners throw it off at new angles every time, so "
        "no two runs are ever the same."),
    "escape_clone": (
        "Headphones on. A ball bounces inside spinning rings, and every time a ball gets through a "
        "gap it becomes two: the new one flies off as its mirror image. One ball turns into a whole "
        "swarm, doubling ring after ring."),
    "polygon_flips": (
        "Headphones on. A hexagon shrinks and six copies flip out over its edges: seven hexagons "
        "covering the same area as the first one. Repeat this for every hexagon and the outline "
        "turns into a fractal coastline, known as the Gosper island (after Bill Gosper)."),
    "koch_snowflake": (
        "Headphones on. Start with a triangle and push the middle third of every side out into a "
        "small triangle, again and again. Each round makes the edge 4/3 as long, so it grows without "
        "end, while the area stays finite. Helge von Koch described it in 1904."),
    "sierpinski_carpet": (
        "Headphones on. Cut a square into nine and remove the middle one, then do the same to every "
        "square that is left, forever. Each round keeps 8/9 of the area, so the area shrinks towards "
        "zero, yet the carpet stays in one piece. Waclaw Sierpinski described it in 1916."),
    "dragon_fold": (
        "Headphones on. Fold a strip of paper in half many times, then open every fold to a right "
        "angle. Each fold doubles the number of pieces. The result is the dragon curve: it turns "
        "only at right angles and never crosses itself."),
    "pythagoras_tree": (
        "Headphones on. On top of a square sits a right triangle with two smaller squares on its "
        "short sides; repeat on every new square. By Pythagoras' theorem (a² + b² = c²) "
        "the two new squares always add up to the area of the one below, so every level of the tree "
        "has the same total area."),
    "hilbert_line": (
        "Headphones on. A single line visits every cell of a grid exactly once without crossing "
        "itself. Each round every cell splits into four and the line bends to visit all of them. "
        "David Hilbert described this space-filling curve in 1891."),
    "pi_blocks": (
        "Headphones on. A small block sits between a wall and a much heavier block sliding towards "
        "it. Every collision is perfectly elastic. Count all the hits: when the big block is 100^k "
        "times heavier, the count gives the first digits of pi (3, 31, 314, 3141 ...). Shown by the "
        "mathematician Gregory Galperin in 2003. The circle underneath shows why."),
    "caustic_cup": (
        "Headphones on. Parallel rays of light fall into a round mirror and reflect off its wall. "
        "Where many reflected rays crowd together the light adds up into a bright curve called a "
        "caustic. After one reflection it is a nephroid: the curve you can see in a cup of coffee "
        "in sunlight. Every further reflection, and light from more sides, adds another caustic."),
    "newton_cradle": (
        "Headphones on. Steel balls hang in a row. Lift some and let go, and the same number fly "
        "out on the other side. In an ideal cradle, that is the only outcome that keeps both the "
        "momentum and the energy of the hit the same."),
    "collatz_coral": (
        "Headphones on. Take any whole number: halve it if it is even, triple it and add 1 if it is "
        "odd, and repeat. Every number ever checked (by computer, beyond 2^68) reaches 1, but nobody "
        "has proved that all of them do. Lothar Collatz posed the problem in 1937. Each number's "
        "road to 1 is drawn with a small turn for even and odd steps."),
    "ulam_primes": (
        "Headphones on. Write the whole numbers in a square spiral with 1 in the middle and light up "
        "only the primes. They crowd onto diagonal lines. Stanislaw Ulam noticed this in 1963 while "
        "doodling during a talk."),
    "langtons_ant": (
        "Headphones on. An ant on a grid turns right on a dark tile and left on a lit one, flips "
        "the tile and steps forward. That is the whole rule (Chris Langton, 1986). From an empty "
        "grid it makes chaos for about 10,000 steps, then builds a 'highway' that repeats every 104 "
        "steps forever. Other colour rules make other shapes."),
    "ring_tunnel": (
        "Headphones on. One ball starts in the smallest of hundreds of thin rings (circles or "
        "polygons), each with one turning gap. It bounces without losing energy, and every bounce plays the next note of a "
        "public-domain tune. When it fits through a gap, that ring breaks. Where the gaps happen to "
        "line up it smashes many rings in a row; where they do not, it is trapped for a while. "
        "Did you name the tune before it broke out?"),
    "ring_countdown": (
        "Headphones on. One ball inside a stack of spinning rings, each with one gap, and the "
        "counter shows how many are left. It bounces around the inside until the gaps line up, then "
        "tears through hundreds of rings in one run. Seven runs, one ring left... can it escape?"),
    "tune_rings": (
        "Headphones on. One ball inside thousands of thin spinning rings, each with one gap. Every "
        "bounce knocks, every broken ring clicks, and the music is a famous tune (public domain). "
        "The longest run comes near the end, then the last gold ring. Can you name the tune? "
        "Answer in the comments \U0001F447"),
}

S2_TAGS = {
    "doubling_race": ["exponential growth", "doubling", "powers of two", "million", "math"],
    "gate_maze": ["order of operations", "math puzzle", "math race", "multiplication", "math"],
    "color_race": ["color race", "marble race", "bouncing balls", "chaos", "physics"],
    "melody_escape": ["guess the song", "bouncing ball", "music", "ring escape", "satisfying"],
    "shape_cages": ["ball escape", "bouncing ball", "geometry", "spinning shapes", "physics"],
    "escape_clone": ["ball escape", "bouncing balls", "doubling", "ring escape", "satisfying"],
    "polygon_flips": ["fractal", "gosper island", "hexagon", "geometry", "math art"],
    "koch_snowflake": ["koch snowflake", "fractal", "infinity", "geometry", "math art"],
    "sierpinski_carpet": ["sierpinski carpet", "fractal", "infinity", "geometry", "math art"],
    "dragon_fold": ["dragon curve", "paper folding", "fractal", "geometry", "math art"],
    "pythagoras_tree": ["pythagoras tree", "pythagorean theorem", "fractal tree", "geometry",
                        "math art"],
    "hilbert_line": ["hilbert curve", "space filling curve", "fractal", "geometry", "math art"],
    "pi_blocks": ["pi", "colliding blocks", "elastic collision", "physics", "math"],
    "caustic_cup": ["caustic", "nephroid", "light", "optics", "physics"],
    "newton_cradle": ["newtons cradle", "momentum", "physics", "pendulum", "satisfying"],
    "collatz_coral": ["collatz conjecture", "3n+1", "unsolved math problem", "math art", "number theory"],
    "ulam_primes": ["prime numbers", "ulam spiral", "primes", "number theory", "math"],
    "langtons_ant": ["langtons ant", "cellular automaton", "chaos", "emergence", "math"],
    "ring_tunnel": ["ball escape", "rings", "guess the song", "bouncing ball", "satisfying"],
    "ring_countdown": ["ball escape", "rings", "can it escape", "bouncing ball", "satisfying"],
    "tune_rings": ["ball escape", "rings", "guess the song", "name the tune", "satisfying"],
}

S2_HASHTAGS = {
    "doubling_race": "#shorts #math #exponential #satisfying #simulation",
    "gate_maze": "#shorts #math #puzzle #satisfying #simulation",
    "color_race": "#shorts #satisfying #marblerace #physics #chaos",
    "melody_escape": "#shorts #satisfying #guessthesong #music #physics",
    "shape_cages": "#shorts #satisfying #physics #geometry #simulation",
    "escape_clone": "#shorts #satisfying #physics #simulation #oddlysatisfying",
    "polygon_flips": "#shorts #fractal #math #geometry #satisfying",
    "koch_snowflake": "#shorts #fractal #math #snowflake #satisfying",
    "sierpinski_carpet": "#shorts #fractal #math #geometry #satisfying",
    "dragon_fold": "#shorts #fractal #math #dragoncurve #satisfying",
    "pythagoras_tree": "#shorts #fractal #math #pythagoras #satisfying",
    "hilbert_line": "#shorts #fractal #math #geometry #satisfying",
    "pi_blocks": "#shorts #pi #physics #math #satisfying",
    "caustic_cup": "#shorts #physics #light #optics #satisfying",
    "newton_cradle": "#shorts #physics #newtonscradle #satisfying #science",
    "collatz_coral": "#shorts #math #collatz #unsolved #satisfying",
    "ulam_primes": "#shorts #math #primes #numbers #satisfying",
    "langtons_ant": "#shorts #math #chaos #emergence #satisfying",
    "ring_tunnel": "#shorts #satisfying #guessthesong #physics #simulation",
    "ring_countdown": "#shorts #satisfying #ballescape #physics #simulation",
    "tune_rings": "#shorts #satisfying #guessthesong #physics #simulation",
}
