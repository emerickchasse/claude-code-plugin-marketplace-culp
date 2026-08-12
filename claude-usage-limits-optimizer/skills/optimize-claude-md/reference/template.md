# A CLAUDE.md template

Copy the skeleton, delete the sections that do not apply, and keep the whole
thing in the low thousands of tokens. Every line here is paid for on every turn
of every session and inside every subagent, so the test for keeping a line is
not "is this true" but **"would this change what Claude does on a turn that has
nothing to do with it?"**

---

```markdown
# <Project name>

<One sentence: what this is and who uses it. The cheapest line in the file and
the one that prevents the most wrong assumptions.>

## Commands

<Only the ones that are not guessable from the repo. If `npm test` works, do not
write it down — Claude will find it. Write down the ones with a surprise:>

    bin/setup-dev.sh          # rebuilds both virtualenvs; the app needs two
    pytest api                # run from the repo root, not from api/
    npm run build -- --watch  # the bare form silently skips the theme

## Architecture

<The shape a reader cannot infer from the tree in one pass: what talks to what,
which directory owns which responsibility, where the boundary is. Three to eight
lines. Not a directory listing.>

## Conventions

<Only where this project differs from the language's defaults or from what a
competent person would assume. "We use pytest" is noise. "Tests live beside the
source, not in tests/" is a rule.>

## Constraints

<Things whose violation is expensive and not visible from the code: a pinned
dependency that breaks above a version, a file whose modes the checkout reverts,
a table nothing else may write. Give the consequence, not just the rule — a rule
with a reason survives; a bare prohibition gets rationalised around.>

## Where to read more

<One line per procedure that moved into a skill or a doc. This is what stops the
next session concluding the rule never existed.>

- Deploying: `/deploy`
- Release process: `docs/release.md`
- Adding a language decoder: `api/decoders/README.md`

## Compact instructions

<What /compact should preserve. Cheap, and it makes auto-compaction lose less of
what mattered.>

When compacting, keep test output, the code changes made, and any decision the
user explicitly approved. Drop file listings and search results.
```

---

## What does not belong

| Not this | Because | Instead |
| --- | --- | --- |
| API or library documentation | It is long, it is versioned, and it is needed on a minority of turns | A skill, or a link |
| A directory tree | Claude can list the directory in one cheap call | Three lines of architecture |
| Onboarding narrative, project history | Written for a human's first day, paid for on every turn forever | `docs/`, linked in one line |
| Step-by-step procedures | Needed when performing them, not otherwise | A skill with a `description` saying when |
| Coding style already enforced by a formatter | The formatter wins anyway | Nothing |
| Anything the code states plainly | Duplication drifts, and the stale copy is believed | Nothing |
| "Be careful", "write good code", "think step by step" | It changes nothing and dilutes the rules that do | Delete |

That last row is worth being blunt about. Filler instructions are not neutral:
they cost tokens on every turn *and* they make the real constraints harder to
pick out of the surrounding noise.

## Sizing

Rough bands against a 200K window, measured with `count-tokens`:

| Always-loaded total | Verdict |
| --- | --- |
| Under 2,000 | Healthy. Leave it. |
| 2,000 – 5,000 | Fine if it is all rules. Suspicious if it contains procedures. |
| 5,000 – 10,000 | There is reference material in there. Move it. |
| Over 10,000 | It is also being paid by every subagent. Fix this before anything else. |

Anthropic's own guidance is to keep the file under about 200 lines. Treat that
as a smell test rather than a limit: 200 lines of dense rules can be fine, and
80 lines of tutorial is not.

## The hierarchy loads in full

All of these load, and they add up:

    ~/.claude/CLAUDE.md      every project you open, on every machine
    <repo>/CLAUDE.md         this project
    <repo>/CLAUDE.local.md   this checkout, not committed
    managed policy files     set by an administrator

Someone who has trimmed the project file and still sees a full context should
look at the personal one. It is the file nobody remembers writing, and it is
charged against every project they touch.
