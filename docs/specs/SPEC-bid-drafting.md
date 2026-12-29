# SPEC: find open tenders and draft a bid file

Status: draft for owner review, 2026-12-26. First slice built on the owner's request.

## Why

Someone at a small company reads a declaration of 80 to 300 pages to answer three questions: do
we qualify, what must we submit, and what do we already have. This slice does the first pass and
shows where each answer came from. A person still decides, completes, signs and submits.

## What it does

`python -m nima bids find` lists open KIMDIS tenders that fit CPV, region and budget filters.

`python -m nima bids draft REFERENCE --company FILE --output FILE.html` downloads one declaration
and writes a Greek draft with six parts: the tender in brief, a document checklist, a cover letter,
a solemn declaration, the technical offer table and the price table.

| Input | Where it comes from |
|---|---|
| Notice and declaration | KIMDIS open data (CC BY 4.0), archived before parsing |
| Company facts | A private JSON profile the bidder writes. Nothing is looked up or guessed |

## Rules

1. Every requirement is a quotation from the declaration with its page number.
2. A company fact that nobody supplied stays a visible blank. Prices are always blank.
3. The draft lists what was not read: missing sections, pages without text and later
   clarifications. Annexes are searched only for passages that ask for a paper, and technical
   specifications are not checked.
4. "Not found" is never shown as "not required".
5. The output is a new private file. An existing file is never overwritten.
6. No AI model is used. Fixed rules read the standard sections of the declaration templates
   for goods and services and for works.
7. Nothing is submitted, sent or signed.
8. Every passage that threatens exclusion is quoted, wherever it stands. The list of rejection
   reasons that every declaration repeats is left out.
9. A paper asked for only in an annex is marked as such, and a person decides whether it goes in
   with the bid or is the winner's to deliver.

## Company profile

```json
{
  "version": "nima-company-profile-v1",
  "name": "ΕΠΙΝΟΗΜΕΝΗ ΕΤΑΙΡΕΙΑ ΙΚΕ",
  "tax_id": "000000000",
  "representative": "Όνομα Επώνυμο",
  "documents": [{"type": "iso_9001", "title": "ISO 9001:2015", "valid_until": "2028-01-31"}],
  "contracts": [{"title": "Έργο", "client": "Δήμος", "year": 2025, "amount": "80000", "cpv": "48000000-8"}]
}
```

Only `version` and `name` are required. Other details are `tax_office`, `registry_number`,
`address`, `email`, `phone`, `representative_role` and `description`. Document types are the keys
in [`requirements.py`](../../src/nima/bids/requirements.py) or `iso_` and the number.
Keep the profile and the drafts outside Git.

## Evidence so far

The rules were written against eight real declarations. Three others were then read by hand and
compared with the output, for the sections that say what goes in with the bid:

| Check on the three | First run | After fixes |
|---|---|---|
| Documents to submit with the bid | 9 of 11 | 11 of 11 |
| Guarantee amount | 3 of 3, with one extra wrong amount | 3 of 3 |
| Offer validity | 3 of 3 | 3 of 3 |
| ISO standards | 8 of 8 | 8 of 8 |

The second column is not an independent result, because the fixes came from these same documents.
The reading was done by the coding agent, so it is not a hand certification either. A supplier's special
certificate (one of the three asks for a reseller letter) appears in the technical table but not in
the checklist.

**Unseen tenders, 2026-12-26.** The five GreekDocBench tenders were run before any rule changed,
and an agent compared the output with the documents.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Standard declaration | 2 (one open, one negotiated) | 7 of 8 (HACCP certificate missed) |
| Free-form invitation, one of them a scan | 3 (none open) | 0 of 12, reported as not found |

It also listed 1 of 5 ISO standards when "ISO" was written once for all, and read a table of lots
as 17 guarantee amounts. All three faults are fixed and tested. A document without the standard
sections now stops with `terms_not_found` and writes no draft. Only one of the five was an open
tender, so accuracy on the tenders `find` returns is still based on very few documents.

**Ten open tenders, 2026-12-26.** Chosen by a fixed random rule from 126 open tenders outside
health published in the previous days, one per buyer. The rules were frozen first and an agent
compared the output with the documents.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 4 | 14 of 17 |
| The buyer's own format | 1 | 5 of 8 |
| Works, which use another standard declaration | 3 | 0 of 9, stopped with `terms_not_found` |
| The attached file is not the declaration (a new deadline, an EU notice) | 2 | 0 of 1, stopped with `terms_not_found` |

On the four standard declarations the guarantee and the bid validity were right every time. The
three missed documents are asked for only in the technical annex, which the rules do not read. One
item was listed too early: samples that are due only if the buyer asks. A person has not yet checked
the comparison.

The rules were then extended to the annexes, the threats of exclusion and the works declaration. On
the same tenders they now list 34 of the 35 documents (all but the EU notice), three of them marked
"asked for in an annex". **That is not an accuracy score**, because the fixes came from these
documents. The annex list also shows passages that ask for nothing or concern only the winner, so it
needs a person.

**Ten more open tenders, 2026-12-26.** The next ten from the same random list, with the rules frozen
at that point. An agent listed the documents of each tender before it saw the output.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 5 | 20 of 35 |
| Works, standard declaration | 3 | 4 of 9 |
| Standard declaration with a broken text layer | 1 | 0 of 6, stopped with `terms_not_found` |
| Call-off under a framework agreement | 1 | 0 of 9, stopped with `terms_not_found` |
| **All** | **10** | **24 of 59** |

On the five standard declarations the three basic documents (ΕΕΕΣ, declaration, guarantee) were
found every time, 15 of 15. Of the documents each buyer adds, 5 of 20 were. No wrong guarantee
amount or validity was shown, but two guarantee amounts were left blank although the text gives
them. This count splits the documents a buyer adds more finely than the earlier one, so the two
totals should not be compared directly. A person has not checked it.

Faults this showed, and what was done after the score:

- Two works declarations have spaces inside words, so the list of documents was not found and the
  ΕΕΕΣ was shown as "winner only". The spaces are now closed with the document's own words, and the
  ΕΕΕΣ and the guarantee can no longer be listed as winner only.
- A technical annex was skipped when its title also named the budget. It is now read.
- One declaration was saved by Word 2007, which stores Calibri's Greek letters as their neighbours
  ("τθσ" for "της") and gives some pairs, such as κ and θ, the same code. Each letter is still drawn
  at its own width, so the text is now put right from the letter and its width. On that file, words
  also seen in the other 35 tenders rose from 41% to 96%, and five of its six documents are listed.
  Another font stored wrongly still stops with `document_letters`.
- That file gives each lot's guarantee in its own sentence, which stopped the run once it could be
  read. All the amounts are now kept.
- Papers named without a usual keyword are still missed: CVs, equipment lists, training programmes.

These fixes came from the same tenders, so they were scored again on new ones.

**Ten more open tenders, 2026-12-27.** The next ten from the same random list, with the rules frozen
after those fixes. An agent listed the documents of each tender before it saw the output.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 6 | 24 of 51 |
| Works, standard declaration | 1 | 3 of 3 |
| Invitation addressed to one bidder | 2 | 0 of 10, stopped with `terms_not_found` |
| Answers to questions about an earlier declaration | 1 | nothing to find, stopped with `terms_not_found` |
| **All** | **10** | **27 of 64** |

**The share found did not improve:** 42%, against 41% the day before. Every guarantee amount and
validity was right in the seven declarations, and the ΕΕΕΣ and the guarantee were always found. The
reading faults fixed before this run did not come back. Of the 27 documents missed in the seven
declarations:

- Ten are shown, but only as something the bidder declares in the ΕΕΕΣ. The tender asks for the paper
  itself with the bid, in the section on proof or in an annex.
- One, a list of past contracts, is shown as winner only although the annex asks for it with the bid.
- Sixteen are not listed as documents. Seven of these are in one tender that keeps its list in an
  annex and under a heading the rules did not recognise.

A document counts as found only when the quote shown is about that document. Two declarations that
the output names, but backs with a passage about something else, are therefore counted as missed.

**Then fixed: papers shown for a later stage.** The eleven above are now shown as due with the bid,
with the passage that says so next to the one that describes the paper:

- The section on proof can want the papers of a numbered paragraph "with the submission of the bid".
  Its section then moves from "declared in the ΕΕΕΣ" to "goes in with the bid".
- A bulleted list in an annex, after a passage saying that bidders submit papers, is due with the bid.
- A list of past contracts is recognised in a longer sentence, and a trade register by its full name.

On the 46 tender files read so far, only three changed: the two these faults came from, and one from
the earlier run that now lists a contracts list it had missed. **That is not an accuracy score.** It
needs tenders the rules have not seen.

**Ten more open tenders, 2026-12-27, second set.** The next ten from the same random list, leaving
out two about hospitals, with the rules frozen after that fix. An agent listed the documents of each
tender before it saw the output.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 3 | 11 of 15 |
| Works, standard declaration | 4 | 12 of 12 |
| Works declaration with Greek letters stored wrongly | 1 | 0 of 3, stopped with `document_letters` |
| Two-page summary of a works declaration | 1 | 0 of 1 |
| Deadline extension | 1 | nothing to find |
| **All** | **10** | **23 of 31** |

**The 74% is not comparable with the 42% before it.** Works declarations ask for only the three basic
documents (ΕΕΕΣ, declaration, guarantee), and half of this set are works declarations. In the seven
declarations that could be read, the basic documents were found every time, 21 of 21. Of the
documents a buyer adds, 2 of 6 were. No document was shown for the wrong stage, and no wrong guarantee
amount or validity was shown. Fixed after the score:

- One guarantee amount was left blank because the text writes it as "(2.000,00) ευρώ".
- One bid validity was left blank because the PDF lost the chapter number of its heading (".4.5" for
  "2.4.5").
- In one works declaration the section on proof was not found, so no winner document was listed. The
  PDF puts tabs between the words of that heading.

On the 56 tender files read so far, four changed: these three, and one from an earlier run whose
guarantee amount had been left blank for the same reason. **That is not an accuracy score**, and the
23 of 31 does not move, because it counts documents to submit. Faults still open:

- A compliance table with no title is not listed.
- A short summary of a declaration gives no guarantee, although the text states it.

The owner checked the list of documents of one of the ten tenders against its two pages of contents
and found it right. A person has not checked the other nine.

**Then fixed: papers without a usual name.** In the two sections that list the papers of the bid, an
item is now listed when it opens with a kind of paper: an application, an attestation, a description,
a report, a permit or a table. Every item of such a kind is quoted, because each is a paper of its
own. The other items stay out: most of them are statements or headings, not papers. On the 56 tender
files read so far, six changed. They list eleven more kinds of paper, all of them asked for with the
bid, and nothing was lost. Three of the eleven are in the tender the owner checked, where all eight
documents are now listed. **That is not an accuracy score**, because the rule was written from these
files.

**Ten goods and services tenders, 2026-12-27, third set.** The next ten goods and services tenders
from the same random list, leaving out works, studies and health. The rules were frozen after the fix
above. An agent listed the documents of each tender before it saw the output.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 9 | 47 of 78 |
| EU notice form, without the terms | 1 | 0 of 2, every section reported as not found |
| **All** | **10** | **47 of 80** |

**59%, against 24 of 51 (47%) on the six goods and services declarations of the first set.** The
tenders differ, so part of the change can be chance. In the nine declarations:

- The basic documents were found every time, 26 of 26. One tender asks for no guarantee, and none was
  listed.
- Of the documents a buyer adds, 21 of 52 were found.
- Every bid validity was right. No wrong guarantee amount was shown, and one was left blank because
  its section was not found.
- Five missed documents are shown for a later stage, although the tender wants them with the bid.
- Two documents that nobody asks for are listed: samples and a certificate, each from a passage about
  something else.

A document counts only when it has its own entry. Five of the missed ones can be read inside the
quote of another document. No person has checked these ten lists.

**Then fixed: the five shown for a later stage.** A list in an annex is now due with the bid when the
passage before it says that bidders file those papers with their bid. Its items can be numbered or
lettered, and one item can run on into a paragraph of its own. Tax and social security clearance are
both recognised when the text names them in one phrase. On the 66 tender files read so far, three
changed: the ones these faults came from. The five are now due with the bid, and one more paper is
listed. **That is not an accuracy score.**

**Then fixed: papers wanted outside the standard list.** Buyers also ask for papers in the award
criteria, in a specification or in an annex. `src/nima/bids/filed.py` now reads:

- A sentence, anywhere, that files something with the bid, unless it is the template's own text on
  joint bids, subcontractors or the form of papers.
- A list that follows such a sentence, and a list in the award criteria that follows "will be filed:".
- A paragraph that the list of bid papers points to, such as "the papers named in paragraph 2.2.6".
- More kinds of paper: CVs, degrees, E3 tax forms, performance certificates, training programmes,
  service networks, price lists, authorisations, management proposals and type approvals.

Of the 27 papers on the ten lists that were still missed, 15 are now listed and 12 are not. The rules
were written with those papers in view, so **that is not an accuracy score**; only tenders the rules
have not seen can give one. Across all 66 tender files the change was read line by line: no paper
disappeared. Still open: papers described in other words, such as a country of production or a
drinking-water certificate, the EU notice form, and the two that nobody asks for.

**Ten goods and services tenders, 2026-12-27, fourth set.** The next ten from the same random list, on
the same terms. The rules were frozen after the fix above. An agent listed the documents of each tender
before it saw the output.

| Kind | Tenders | Documents to submit found |
|---|---|---|
| Goods and services, standard declaration | 8 | 45 of 64 |
| Short invitation, no standard sections | 1 | 0 of 3, every section reported as not found |
| Notice of a change, names no document | 1 | 0 of 0 |
| **All** | **10** | **45 of 67** |

**67%, against 59% on the third set.** The rules from before the last fix, run on these same ten files,
find 38 of 67 (57%). All seven documents gained are in one tender, so the size of the gain is uncertain.
In the eight declarations:

- The basic documents were found every time, 24 of 24.
- Of the documents a buyer adds, 21 of 40 were found.
- Every bid validity was right. Seven of eight guarantee amounts were right and none was wrong. The
  other is set per lot, so the amount is blank and the page of the table is shown.
- Two missed documents are shown for a later stage, although the tender wants them with the bid.
- **Six documents that nobody asks for with the bid are listed, up from two on the third set.** Three of
  them come from the last fix. Two more entries repeat a document that is already listed.

The documents still missed are mostly described in the buyer's own words: a collective agreement, a
financial analysis table, a methodology, an insurance policy. No person has checked these ten lists.

**Then fixed: the six nobody asks for.** A document is no longer listed as due with the bid because of:

- A note on what the winner files later with the award papers.
- The law's own sentence on the form of leaflets.
- The next row of a table that runs into a demand.
- The contract on personal data, which speaks of what the bid already declared.
- An example in brackets, such as "requirements for each kind (e.g. ISO, CE marking)".

An attestation that a more exact rule names is listed once. Across the 76 tender files read so far, only
the two tenders with these faults changed: the six are gone or back at their later stage, one repeat is
gone, and no other document moved or disappeared. **That is not an accuracy score**, because the rules
were written with those papers in view. Still open: a sentence that sends the reader to "the certificates
above" is listed as a certificate of its own.

**Then fixed: the 22 documents missed on the fourth set.** All 22 are now listed. The reader now takes:

- More kinds of listed item: forms, methodologies, plans, project teams, organisation charts, insurance
  policies, turnover, copies of licences and the country of production.
- What goes in beside the price: the analysis of labour cost and the collective agreement.
- Cases of the section on proof that the bid list points to, such as "B.2 and B.6 of 2.2.9.2".
- OHSAS 18001, unless ISO 45001 is accepted beside it.
- Short invitations without the standard sections. Their documents are listed for a person to say when
  each is due.

**That is not an accuracy score**, because the rules were written with these 22 in view. Across the 76
tender files the change was read line by line: 21 files changed, 42 entries are new, two moved to the
stage the tender states, and none disappeared. Nima's company file cannot record the new kinds yet, so an
insurance policy or a collective agreement shows as missing even when the company has it.

**Ten goods and services tenders, 2026-12-28, fifth set.** The next ten from the same random list, on
the same terms. The rules were frozen after the fix above. An agent listed the documents of each tender
before it saw the output. All ten are full declarations.

| Documents to submit | Found |
|---|---|
| The basic three: ESPD, declaration, guarantee | 30 of 30 |
| Documents a buyer adds | 27 of 71 |
| **All** | **57 of 101** |

**56%, against 67% on the fourth set.** The rules from before the last fix, run on these same ten files,
find 53 of 101 (52%), so the fix gained four documents here and 22 on the tenders it was written for.
One tender asks for 31 documents, mostly test certificates and makers' guarantees, and Nima found 14.
Without it the result is 43 of 70 (61%).

- **One guarantee amount was wrong.** The number of a table row was read as €1. The five sets of ten
  before this one showed none.
  Eight were right, and one was blank because the tender gives only a percentage.
- Every bid validity was right.
- Three missed documents are shown for a later stage, although the tender wants them with the bid.
- Three documents that nobody asks for with the bid are listed, down from six. One entry is a repeat.
- The agent's own list missed one document that Nima found. The list was locked, so it is not counted.

The documents still missed are mostly items of long lists in the technical offer: test certificates,
makers' guarantees, methodologies and insurance policies. No person has checked these ten lists.

**Then fixed: the wrong guarantee amount.** A row number under a heading with a euro sign is no longer
read as money. The amount is left blank and the page of the table is shown. None of the 76 older tender
files changed, and nothing else changed in these ten.

**Then changed: papers no rule names are kept in the tender's own words.** Rules for one kind of paper
at a time did not carry over: the last three fair scores were 59%, 67% and 56%. Two general rules now
sit behind the named ones, and still use no model:

- When a passage says that the list after it goes in with the bid, every item of the list is a paper.
  An item no rule names gets an entry titled with its own opening words. So does a second paper of the
  same kind, such as the ISO 14001 of another maker.
- A sentence that wants something filed with the bid gets an entry even when no rule can name it.

What a bidder only states or declares, pointers to other paragraphs and the template's own sentences
are left out. On the ten tenders of the fifth set 90 of 101 documents are now listed, and none is at the
wrong stage. **That is not an accuracy score**, because the rules were written with these tenders in
view. In the 76 older files, 18 entries are new and no document disappeared: 14 are asked for, three
repeat a paper already listed and one is wrong. The draft shows these entries as "to prepare", because
the company file cannot hold them.

Of the 11 still missed, four stand in a table of contents, two are a second paper inside another
paper's item, and five are asked for in plain sentences the rules do not recognise.

**Ten goods and services tenders, 2026-12-28, sixth set.** Ten notices whose buyers were in no earlier
set, drawn in a seeded order. The rules were frozen after the change above. An agent listed the
documents of each tender before it saw the output.

| Documents to submit | Found |
|---|---|
| The basic three: ESPD, declaration, guarantee | 28 of 30 |
| Documents a buyer adds | 7 of 24 |
| **All** | **35 of 54** |

**65%, but the last change did not carry over.** The rules from before it find 34 of 54 on these same
ten files, so it gained one document. The total is higher than on the fifth set (56%) because these
tenders ask for fewer extra documents. On those extra documents the result is lower: 29% against 38%.

- Ten of the 19 missed documents stand in a table of contents for the technical offer, in two tenders.
- Five are in one tender that does not use the standard template. The ESPD and the declaration are among
  them. Nima names ten chapters it could not find there.
- Three are a technical offer asked for as a file, and one is a set of compliance tables.
- One of the seven is a borderline match: a general certificate entry that also quotes another paper.
- **One guarantee was wrong.** A table of two lots gave their budgets beside the right amounts. Seven
  were right and two were blank.
- Eight bid validities were right and two were blank.
- Two documents that nobody asks for with the bid are listed. None is at the wrong stage.

No person has checked these ten lists.

**Then fixed: budgets read as guarantees.** When one amount in a passage is exactly 1% or 2% of another,
the passage is a table with budgets. The amounts are left blank and the page is shown. Of the other 79
tender files on disk, none changed.

**Then changed: the technical offer itself.** Three rules read what the bidder writes for it:

- An annex that sets out the technical offer can hold a table of contents or a short list. Each chapter
  is a paper of the bid. Four of the 80 tender files have one. A fifth describes its papers in long
  paragraphs, which this rule does not read.
- "Because the specifications do not fit the form of the system, they attach the technical offer" adds
  the technical offer as a file of its own. The template's "if they do not fit" does not. Eight files
  have a sentence of this kind.
- An annex titled as a compliance table is due with the bid, also when no sentence says so.

On the sixth set 49 of 54 documents are now listed. The five missed are all in the tender with its own
format. **That is not an accuracy score**, because the rules were written with these tenders in view, and
the change before this one gained 33 documents that way and one on new tenders. Across the 80 files the
change was read line by line: 13 files changed, two compliance tables moved from "in an annex" to "with
the bid", and no document disappeared. Every new entry quotes a passage that asks for it. In some tenders
the technical offer now has its own entry beside the forms and descriptions it is made of.

## Done when

- A reviewer marks every required document on tenders the rules have not seen, and the misses are
  counted. Eighty open tenders have been compared by an agent; a person has checked the list of one.
- One real bids lead compares a draft with their own file and says what was wrong or missing.

## Not in this slice

Checking technical specifications, model-written text, a screen, saved tenders or alerts, clarifications,
the ΕΕΕΣ XML file, and any submission to ΕΣΗΔΗΣ. A model may read source text only after
[SECURITY.md](../SECURITY.md) is updated and it is measured on Greek tasks.
