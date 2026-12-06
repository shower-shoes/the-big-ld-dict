# The apparatus

## Seven starting marks

The left column names operations a reader can perform on places, marks and possibilities. The marks in the first chapter come without definitions in the controlled language. Carry out the operations with coins and paper, or with positions and values in a program. A word that names a physical kind also calls for examples of that kind in the shared world.

| Mark | Operation for the reader |
| --- | --- |
| `@` | Attend to a position or the present selection. Point to the first of two coins and keep it in view. |
| `.` | Make a trace or take a trace as an item. Dot a sheet where the first coin sits. |
| `-` | Make or recognize a distinction. Keep two dots apart even when they look alike. |
| `\|` | Admit either branch and admit both when both are available. Accept a coin if it is heads up or inside a circle. |
| `!` | Invert the test. The coin passes `!H` when it fails `H`. |
| `:` | Put a name in relation to what the name points to. Bind a chalk mark to the first coin, then find the coin using that mark. |
| `<` | Compare under the order chosen for this act. On a left-to-right line the earlier dot passes `<` against the later dot. |

Six marks come from [`boot/asm`](witnesses/asm). The Redactor adds `<` so relations can preserve which way they point. Reverse the operands to read `>`. The count of seven describes this edition’s starting vocabulary. Other choices of basis can combine operations under a single mark.

The left of a TSV row is the term being bound. The right is its recipe. The tab, whitespace and chapter order give the recipe its structure. The punctuation above can also occur inside a recipe as a dependency. A period used between lines of linked text gives the reader a place to stop or reset attention. Capitalization, Unicode glyphs, headings, this apparatus and the preserved witnesses come from the presentation or the source record.

Here are four ways to try the recipes. Letters and parentheses in these examples stand for inputs and grouping in the apparatus.

- Point at a coin for `this`. Compare the very same coin through its chalk name for `same`, and point to the second coin for `other`. Comparison involves the thing being tracked. Two coins can share a color and still be distinct as items.
- For `and(A,B)`, reject either failure. Its expansion is `!( !A | !B )`. For `if(A,B)`, compare `!A | B`. Take (these distinctions in two acts by flipping coins to supply the two values.
- Set two events in order on a line. `before(A,B)` asks `A < B` in that ordering. For `after`, swap the inputs. Put a ruler upright with its zero at the floor. Read `below` and `above` on that axis. Throwing the ruler on the floor changes the axis you are using.
- Give a set of coins and a test. `some` succeeds when you find a coin that passes. `every` succeeds when you can find no coin that fails. On an empty sheet `some` fails and `every` passes. Two marks for count, `0` and `1`, are named for no selected item and for one selected item. A row of such marks becomes a binary number under a distinct positional rule.

## Handoffs

Firmware supplies deixis, distinction, order, quantities, marks and simple operations on them. It gives the bootloader a vocabulary for initial state, addressable places, instructions, programs and memory. The bootloader hands control to a kernel. The kernel proper supplies the vocabulary of the acting human in a shared world. Drivers and Arch use that vocabulary to talk about acquired practices, sciences and scripts.

On x86, firmware can start a bootloader, which loads and starts an operating-system kernel. Ring 0 and Ring 3 label processor privilege levels. A shell can run in Ring 3 and ask the kernel to open a file. System Management Mode is a distinct processor mode entered on a System Management Interrupt. Firmware can resume the interrupted context afterward. This edition uses the computing sequence as its organizing analogy. [Intel 64 and IA-32 Software Developer’s Manual, system programming guide](https://www.intel.com/content/www/us/en/content-details/812391/intel-64-and-ia-32-architectures-software-developer-s-manual-combined-volumes-3a-3b-3c-and-3d-system-programming-guide.html)

SHN gives names to recurring problems such as knowing who helped, judging a promise, sharing care, learning a rule and handling a threat. It gives separate entries to observations, hypotheses and evidence. A term for a possible evolved mechanism supplies a question people can test. The reader can follow “adaptation” to the terms for survival and reproduction, and “individual difference” to variation. The inherited MBTI entries sit with acquired practices and describe the scheme’s labels. [Leda Cosmides and John Tooby, *Evolutionary Psychology: A Primer*](https://www.cep.ucsb.edu/wp-content/uploads/2023/06/Evolutionary-Psychology-A-Primer-CosmidesTooby1993.pdf)

Arch borrows *sn* and *mn* for two ways of reading a mark. In `根` a reader can find a cue to sense in `木` and a cue to sound in `艮`. In alphabetic writing the letters of a word may cue its sound while the whole written word also cues its sense. The script descriptions follow these overlapping jobs across different writing traditions. A code-point recipe keeps a character distinguishable when it resembles a mark from another script. Older pronunciation shorthand remains available in its witness, where it can be read as the source author’s shorthand. [The Unicode Consortium, Unihan database](https://www.unicode.org/reports/tr38/) · [Unicode charts for character identity](https://www.unicode.org/charts/)

## The witnesses

- [`witnesses/asm`](witnesses/asm) preserves the first boot text, including its failed tries. The canonical `atomic` entry takes the boot sense of *atom*. The chemistry sense keeps `atom` in Drivers.
- [`witnesses/univ`](witnesses/univ) preserves the second boot text. Its physical place and digital directory each get an entry. Its list of places becomes `path`. Its claimed atomic words come into the graph in ordered layers.
- [`witnesses/big-ld-dict.json.gz`](witnesses/big-ld-dict.json.gz) stores all 1,081 UTF-8 texts in the local Big LD Dict compilation, keyed by relative path. Decoding with `gzip` and `json` recovers the text of each file, including original empty notes, link notation and punctuation. Its nonempty introductions, glosses, jokes and character comparisons are visible in the source reader.
- [`concordance.tsv`](concordance.tsv) points every Big LD Dict note and the relevant numbered lines in the boot files to at least one implemented term. More than one source note can point to the same sense. The shoe and the act of booting have separate entries. The divine name YHWH has a separate entry from the application. Latin upper- and lowercase letters have distinct IDs so they can each be named where needed.

The earlier edition marks 261 English notes as atomic. Those notes now point to derived entries in the new vocabulary. Empty Latin notes name coded letter forms. The two empty IPA notes for `ʔ` and `ʕ` retain their identities and receive articulatory glosses. Some source jokes supply a memorable image, as with the lion and its haircut. Descriptions of peoples, bodies, practices and beliefs now give readers a basis for recognizing the subject. Where a premise is part of a belief or story, the entry gives that attribution.

The cover’s mark uses the normalized geometry in [*We the Nameless*, `ld-logo.tex`](https://github.com/logos-demos/we-the-nameless/blob/705b422d0dde95000535792d391c3558dbd22f82/ld-logo.tex), also used in *The Old Books*. The second L is the first turned halfway around the center. “J / EP / R” names the letter J, the evolutionary psychology tradition and the Redactor in the sense used in biblical scholarship.
