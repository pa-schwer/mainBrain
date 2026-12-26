# Fighting Complexity: the talk behind this skill

Source: Rémi Guyot, *Fighting Complexity*, a product meetup talk given
while he was VP Product at BlaBlaCar, published by TheFamily in December
2018 ([slides](https://www.slideshare.net/slideshow/fighting-complexity-by-rmi-guyot-vp-product-blablacar/126340422)).
What follows is a paraphrase in mainBrain's words. No slide is reproduced.
Read it when a section of `SKILL.md` needs its reasoning, or when the
founder asks where a rule comes from.

## The argument in four moves

1. **"Keep it simple" is the wrong starting point.** It assumes
   simplicity is the natural state and complexity a mistake. Guyot
   reverses it: things are complex from the start. A team that has not
   accepted this keeps waiting for a simple situation that never comes.
2. **Accept the situation, then act.** His opening example is an
   emergency card on a boat, rewritten with a new first step: accept what
   is happening. Panic, or refusing the situation, makes every next step
   worse. A product team behaves the same way when it denies complexity.
3. **The work happens on a battlefield.** Picture a line with
   complexity at one end and simplicity at the other. Product work is
   the ground between them. Running away from complexity toward an
   imagined simplicity is the dangerous zone, because the problem is
   still there, now unattended. The team holds the battlefield and
   pushes it toward simplicity.
4. **Build antibodies.** A body does not avoid every germ; it builds
   antibodies for the germs it meets. A team builds one antibody for
   each place where complexity gets in.

## Where complexity gets in, and the antibody for each

| Risky situation | Antibody | Section of `SKILL.md` |
|---|---|---|
| Roadmap requests | Fanatic focus | 1 |
| Interface design | Simplification review (HORSE / CORSE) | 2 |
| User feedback | Absence testing | 3 |

Use this table to choose a section. A new request for the roadmap calls
for focus, a screen calls for the review, and a user saying "keep it"
or "add this" calls for the absence test.

## Antibody 1: fanatic focus

**The two-list method.** Credited to Pythagoras in the talk; more often
told as Warren Buffett's 25/5 rule.

1. Write down every goal the company could pursue.
2. Circle the few that matter most: three is the usual number. They
   make the first list.
3. Everything else makes the second list. The trap is to treat the
   second list as "do next" or "do when there is time". It is the list
   to avoid at all cost, because these goals are good enough to steal
   attention from the first.
4. Name the first list as the company's priorities. At BlaBlaCar they
   were point-to-point rides, Multipass and Pro. Trust, which everyone
   agreed was important, sat on the second list.

**Saying no.** The answer to a second-list request is not a bare no. It
is: yes, it matters, and we have decided not to focus on it now. That
keeps the respect and the decision, and it can be reopened with
evidence. In this skill it is the Not now list.

**Levels of focus.** Use these to judge a team or a project:

| Level | Meaning |
|---|---|
| 0 | No priorities |
| 1 | Priorities are written down and clear |
| 2 | Level 1, and everyone knows them by heart |
| 3 | Level 2, and nobody works on anything else |

Most teams stop at 1. The method asks for 3: a second-list goal does not
get worked on in passing, not even as a side effect of a first-list
project.

## Antibody 2: simplification reviews

**Why a review.** "A camel is a horse designed by a committee": a
product built by adding every stakeholder's wish turns into a camel. A
review takes a finished design and runs subtraction on it on purpose,
because subtraction does not happen by itself.

**The five operations.** HORSE spells Hide, Organize, Reduce,
Standardize, Eliminate. The talk also reorders the same letters to put
Erase/Eliminate early, which is why `SKILL.md` runs Eliminate first. The
letter order exists for memory. The operations are the method.

**The worked example** is BlaBlaCar's search results page. The verdicts
in the table in `SKILL.md` section 2 come from it.

## Antibody 3: absence testing

**The case.** BlaBlaCar removed ratings from the search results, an
element everyone assumed users needed to choose a ride.

- Qualitative: in usability tests, no regular user noticed the ratings
  were gone.
- Quantitative: flow conversion went up 2 to 10%, depending on the
  platform and the country.

**What it teaches.**

- Users do not report something useless. They report something missing
  when they actually need it. Silence after a removal is evidence.
- Run both halves. The usability test shows whether anyone misses the
  element. The metric shows whether behavior holds or improves.
- The figure is a range, not one number. Quote it as 2 to 10%, by
  platform and country.

## The talk's closing summary, in three lines

- Accept that things are complex from the start.
- Do not avoid complexity: fight it.
- Build the three antibodies: fanatic focus (two lists), simplification
  reviews (HORSE), absence testing (qualitative and quantitative).
