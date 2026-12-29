# Labeling Guide — TrickLabel v1

Read this fully before the practice round. Everyone labels the same way, or the kappa score
(RQ3) and every model result after it are meaningless.

Source of the taxonomy: Tsai et al., WWW 2025, **Table 2** (category and type names copied
exactly; the short definitions below are our own wording). Code mirror: `src/taxonomy.py`.

---

## 1. What you fill in per sentence

| Column | Values | Required |
|---|---|---|
| `label` | `1` = unfavorable financial term, `0` = not | yes |
| `category` | one of the 5 names in §3 (exact spelling) | yes |
| `type` | type code from §3, e.g. `PP2` | yes if `label = 1` (best effort) |
| `annotator` | your initials | yes |
| `notes` | why, if unsure / ambiguous / multiple types | when useful |

Consistency rule: `label = 0` ⇔ `category = Not Unfavorable` (and `type` empty).

## 2. The core question

> **Does this sentence, on its own, impose a cost, a penalty, or the loss of money or a
> financial right on the person agreeing to the terms — beyond simply paying the stated price?**

Yes → `1`. No → `0`. Judge the sentence alone (we label at sentence level, like the paper).

## 3. Categories and types

### Purchase & Billing — `Purchase & Billing` (paper: "Purchase and Billing Terms")
| Code | Type (paper name) | Label 1 when the sentence says… |
|---|---|---|
| PB1 | Immediate Automatic Subscription | buying or signing up starts a recurring charge that continues until you cancel |
| PB2 | Automatic Subscription after Free Trial | a free/discounted trial turns into a paid recurring plan unless cancelled in time |
| PB3 | Unilateral Unauthorized Account Upgrades | the company may move you to a higher plan / higher charges on its own |
| PB4 | Late or Unsuccessful Payment Penalty | late or failed payments add fees or interest |
| PB5 | Overuse Penalty | going over a usage limit triggers extra charges |
| PB6 | Retroactive Application of Price Change | a price change applies to past or already-committed purchases |

### Post-Purchase — `Post-Purchase` (paper: "Post-Purchase Terms")
| Code | Type (paper name) | Label 1 when the sentence says… |
|---|---|---|
| PP1 | Non-Refundable Subscription Fee | subscription fees already paid are kept after cancellation |
| PP2 | No Refund For Purchase | purchases are final / no refunds (beyond what law requires) |
| PP3 | Strict No Cancellation Policy | an order cannot be cancelled once placed or processing starts |
| PP4 | Cancellation Fee or Penalty | cancelling costs money (or is free only before a deadline) |
| PP5 | Non-Refundable Additional Fee | extra fees (booking, service, handling…) are kept even when the item is refunded |
| PP6 | Non-Monetary Refund Alternatives | refunds come as store credit, coupons, vouchers instead of money |
| PP7 | No Responsibility for Delivery Delays | the seller accepts no liability/compensation for late delivery |
| PP8 | Customers Responsible for Shipping Issues | customer bears customs, duties, held/lost-parcel costs |
| PP9 | Customers Pay Return Shipping | customer pays to send a return back |
| PP10 | Restocking Fee | a fee or percentage is deducted from returns |

### Termination & Account Recovery — `Termination & Account Recovery` (paper: "Termination and Account Recovery Terms")
| Code | Type (paper name) | Label 1 when the sentence says… |
|---|---|---|
| TA1 | Account Recovery Fee | getting a suspended/closed/archived account back costs a fee |
| TA2 | Digital Currency, Reward, Money Seizure on Inactivity | points, credits, balances or gift cards are lost after inactivity / expiry |
| TA3 | Digital Currency, Reward, Money Seizure on Termination or Account Closure | balances or digital goods are forfeited when the account is closed or terminated |

### Legal — `Legal` (paper: "Legal Terms")
| Code | Type (paper name) | Label 1 when the sentence says… |
|---|---|---|
| LG1 | Exorbitant Legal Document Request Fee | high fees for requesting records or legal documents |
| LG2 | Forced Waiver of Legal Protections | the customer gives up statutory rights or protections (e.g. Cal. Civil Code §1542 waiver) |
| LG3 | Forced Waiver of Class Action Rights | the customer gives up class actions / class arbitration |
| LG4 | Other Legal Unfavorable Financial Term | another legal clause with a clear financial cost to the customer (e.g. customer pays the company's legal fees) |

### Not Unfavorable — `Not Unfavorable`
Everything else: normal terms, prices stated plainly, shipping times, privacy/cookie text,
headings, contact details, IP clauses, generic liability disclaimers.

> The paper's text says "22 types" but Table 2 prints 23 named rows; LG4 is the catch-all.
> We keep all 23 (decision D-9).

## 4. Decision rules (apply in order)

1. **Negation / customer-friendly → 0.** "We do **not** charge restocking fees", "Refunds are
   issued to your original payment method", "You can cancel anytime at no cost."
2. **Plain price or cost information → 0.** "Shipping costs are based on weight", "Prices
   include VAT." Paying the stated price is not a trap. *Exception:* return shipping paid by
   the customer is PP9.
3. **A right reserved, not a cost → 0** unless money is involved. "We may suspend your
   account" → 0. "We may suspend your account and your credits will be forfeited" → 1 (TA3).
4. **Conditional is still 1.** "If you cancel after 24 hours, a 10% fee applies" → 1 (PP4).
5. **"Except where required by law" does not cancel a no-refund rule** → still 1 (PP2).
6. **Arbitration** *(proposed — confirm in practice round)*: class-action waiver → LG3;
   binding arbitration with no class waiver and no stated cost → 0; arbitration where the
   customer bears fees → LG4. Choice-of-law / jurisdiction alone → 0.
7. **Who pays?** *(proposed — confirm)*: count it if the cost falls on the person accepting the
   terms (shopper, member, user, or a business customer of the site). Terms that bind the
   *company* only → 0.
8. **Several types in one sentence** → pick the most severe (§6), then the most specific;
   list the others in `notes`.
9. **Fragment / heading / unreadable** → 0, note `fragment`.
10. **Not sure after 30 seconds** → choose your best label, write `unsure` in `notes`. These are
    discussed together; never leave a row blank.

## 5. Illustrative examples (written by us)

| Sentence | label | category | type |
|---|---|---|---|
| Your membership renews automatically every month until you cancel. | 1 | Purchase & Billing | PB1 |
| After your 7-day free trial you will be charged $9.99 per month unless you cancel. | 1 | Purchase & Billing | PB2 |
| Late payments incur a fee of 2% per month. | 1 | Purchase & Billing | PB4 |
| All sales are final and no refunds will be issued. | 1 | Post-Purchase | PP2 |
| Orders cannot be cancelled once they have been placed. | 1 | Post-Purchase | PP3 |
| Refunds are provided as store credit only. | 1 | Post-Purchase | PP6 |
| Customers are responsible for all import duties and customs charges. | 1 | Post-Purchase | PP8 |
| Returned items are subject to a 15% restocking fee. | 1 | Post-Purchase | PP10 |
| Reward points expire if your account is inactive for 12 months. | 1 | Termination & Account Recovery | TA2 |
| Any remaining balance is forfeited when your account is closed. | 1 | Termination & Account Recovery | TA3 |
| You waive your right to participate in a class action. | 1 | Legal | LG3 |
| We do not charge restocking fees on returns. | 0 | Not Unfavorable | |
| Orders usually ship within 2 business days. | 0 | Not Unfavorable | |
| These terms are governed by the laws of the State of New York. | 0 | Not Unfavorable | |
| Refunds are processed to your original payment method within 5-7 days. | 0 | Not Unfavorable | |

## 6. Severity (our rating, for Trick Score and OLAP Q9) — *proposal, confirm in practice round*

| Severity | Types |
|---|---|
| 3 high | PB1, PB2, PB3, PB6, PP2, LG2, LG3 |
| 2 medium | PB4, PB5, PP1, PP3, PP4, PP5, PP6, PP10, TA1, TA2, TA3, LG1 |
| 1 low | PP7, PP8, PP9, LG4 |
| 0 | Not Unfavorable |

Category severity = highest type severity in it. Values live in `src/taxonomy.py`.

## 7. Process (Phase 2)

Step-by-step commands: [`labeling_instructions.md`](labeling_instructions.md). Annotators: PT and DS
(both label the 200 overlap rows).


1. **Practice round:** label 20 sentences from `data/label_pool.csv` together; settle rules 6–7.
2. **Overlap set:** the 200 rows with `overlap = True` are labeled by **two** people independently
   (no discussion) → Cohen's kappa for `label` and for `category`.
3. **Rest:** remaining 980 rows split between PT and DS (490 each).
4. **Disagreements and `unsure` rows:** resolved together; record new rules in §8.
5. **Freeze** as `data/labeled/tricklabel_v1.csv`. Test labels never change after training starts.

Labeling sheets must **hide** `pool_source` and `kw_matches` so annotators are not biased.

## 8. Decision log (add rulings from discussion)

| Date | Case | Ruling |
|---|---|---|
| | | |
