# OLAP results

Generated 2026-12-29 20:06 by `python -m etl.olap` from `sql/03_olap_queries.sql`. Best model: **Rules**.

Generated file: re-run the command after each load instead of editing it.

## Q1 ROLL-UP: predicted unfavorable terms by category -> type -> grand total.

`q1_rollup` · 22 rows · 142 ms

| category                       | term_type                                             |     n |
|:-------------------------------|:------------------------------------------------------|------:|
| Legal                          | Forced Waiver of Legal Protections                    | 14180 |
| Legal                          | Other Legal Unfavorable Financial Term                |  5355 |
| Legal                          | Forced Waiver of Class Action Rights                  |  1144 |
| Legal                          | (subtotal)                                            | 20679 |
| Post-Purchase                  | (category only)                                       | 15026 |
| Post-Purchase                  | No Refund For Purchase                                |   457 |
| Post-Purchase                  | Non-Monetary Refund Alternatives                      |   279 |
| Post-Purchase                  | Customers Pay Return Shipping                         |   221 |
| Post-Purchase                  | Cancellation Fee or Penalty                           |   214 |
| Post-Purchase                  | Strict No Cancellation Policy                         |   168 |
| Post-Purchase                  | Restocking Fee                                        |   146 |
| Post-Purchase                  | (subtotal)                                            | 16511 |
| Purchase & Billing             | (category only)                                       | 17146 |
| Purchase & Billing             | Immediate Automatic Subscription                      |   679 |
| Purchase & Billing             | Automatic Subscription after Free Trial               |   535 |
| Purchase & Billing             | Late or Unsuccessful Payment Penalty                  |   452 |
| Purchase & Billing             | (subtotal)                                            | 18812 |
| Termination & Account Recovery | (category only)                                       |  4775 |
| Termination & Account Recovery | Digital Currency, Reward, Money Seizure on Inactivity |   363 |
| Termination & Account Recovery | Account Recovery Fee                                  |   152 |
| Termination & Account Recovery | (subtotal)                                            |  5290 |
| (all categories)               | (total)                                               | 61292 |

## Q2 RQ4: % of websites with >= 1 predicted unfavorable term, by popularity band.

`q2_band_prevalence` · 5 rows · 218 ms

| band_name   |   websites |   websites_with_unfav |   pct_sites_with_unfav |   avg_unfav_terms_per_site |   pct_terms_unfav |
|:------------|-----------:|----------------------:|-----------------------:|---------------------------:|------------------:|
| Top 1K      |         21 |                    20 |                   95.2 |                       88.6 |             16.15 |
| 1K-10K      |        144 |                   130 |                   90.3 |                       52   |             16.69 |
| 10K-50K     |        623 |                   544 |                   87.3 |                       37.2 |             15.4  |
| 50K-100K    |        621 |                   528 |                   85   |                       25.6 |             14.47 |
| Not ranked  |        558 |                   470 |                   84.2 |                       23.1 |             14.22 |

## Q3 SLICE: fix one dimension value (category = Legal) -> its term types.

`q3_slice_legal` · 3 rows · 106 ms

| term_type                              | type_code   |     n |
|:---------------------------------------|:------------|------:|
| Forced Waiver of Legal Protections     | LG2         | 14180 |
| Other Legal Unfavorable Financial Term | LG4         |  5355 |
| Forced Waiver of Class Action Rights   | LG3         |  1144 |

## Q4 DICE: fix values on two dimensions (category = Post-Purchase AND band in the two

`q4_dice_postpurchase_lowpop` · 14 rows · 76 ms

| band_name   | term_type                        |    n |
|:------------|:---------------------------------|-----:|
| 50K-100K    | (category only)                  | 3719 |
| 50K-100K    | No Refund For Purchase           |  147 |
| 50K-100K    | Non-Monetary Refund Alternatives |   82 |
| 50K-100K    | Cancellation Fee or Penalty      |   69 |
| 50K-100K    | Strict No Cancellation Policy    |   58 |
| 50K-100K    | Customers Pay Return Shipping    |   53 |
| 50K-100K    | Restocking Fee                   |   24 |
| Not ranked  | (category only)                  | 3329 |
| Not ranked  | No Refund For Purchase           |   98 |
| Not ranked  | Cancellation Fee or Penalty      |   64 |
| Not ranked  | Non-Monetary Refund Alternatives |   61 |
| Not ranked  | Customers Pay Return Shipping    |   42 |
| Not ranked  | Strict No Cancellation Policy    |   34 |
| Not ranked  | Restocking Fee                   |   26 |

## Q5 DRILL-DOWN, level 1: popularity band.

`q5a_drill_band` · 5 rows · 477 ms

| band_name   |   websites |   unfav_terms |   total_terms |   unfav_pct |
|:------------|-----------:|--------------:|--------------:|------------:|
| Top 1K      |         21 |          1860 |         11517 |       16.15 |
| 1K-10K      |        144 |          7487 |         44859 |       16.69 |
| 10K-50K     |        623 |         23184 |        150547 |       15.4  |
| 50K-100K    |        621 |         15886 |        109795 |       14.47 |
| Not ranked  |        558 |         12875 |         90548 |       14.22 |

## Q5 DRILL-DOWN, level 2: band -> TLD (TLDs with >= 5 sites in the band).

`q5b_drill_band_tld` · 30 rows · 753 ms

| band_name   | tld   |   websites |   unfav_terms |   total_terms |   unfav_pct |
|:------------|:------|-----------:|--------------:|--------------:|------------:|
| Top 1K      | com   |         19 |          1804 |         10975 |       16.44 |
| 1K-10K      | uk    |          7 |           535 |          2987 |       17.91 |
| 1K-10K      | com   |        109 |          5652 |         35452 |       15.94 |
| 10K-50K     | in    |          5 |          1144 |          5252 |       21.78 |
| 10K-50K     | au    |          9 |          1199 |          5834 |       20.55 |
| 10K-50K     | co    |          5 |           185 |           975 |       18.97 |
| 10K-50K     | ca    |          5 |           272 |          1495 |       18.19 |
| 10K-50K     | com   |        478 |         17417 |        114860 |       15.16 |
| 10K-50K     | net   |         16 |           217 |          1658 |       13.09 |
| 10K-50K     | uk    |         17 |           866 |          6985 |       12.4  |
| 10K-50K     | io    |         10 |           290 |          2356 |       12.31 |
| 10K-50K     | org   |         26 |           245 |          2030 |       12.07 |
| 50K-100K    | ca    |          6 |            93 |           366 |       25.41 |
| 50K-100K    | in    |          8 |           211 |          1076 |       19.61 |
| 50K-100K    | au    |          8 |           655 |          3730 |       17.56 |
| 50K-100K    | co    |          7 |           312 |          1834 |       17.01 |
| 50K-100K    | io    |         17 |           320 |          2097 |       15.26 |
| 50K-100K    | com   |        458 |         11979 |         79530 |       15.06 |
| 50K-100K    | uk    |         25 |           761 |          7879 |        9.66 |
| 50K-100K    | net   |         14 |           201 |          2129 |        9.44 |
| 50K-100K    | org   |         31 |           322 |          4259 |        7.56 |
| Not ranked  | io    |         16 |           331 |          1580 |       20.95 |
| Not ranked  | au    |          6 |           242 |          1463 |       16.54 |
| Not ranked  | com   |        387 |          9433 |         63894 |       14.76 |
| Not ranked  | tv    |          5 |            63 |           524 |       12.02 |
| Not ranked  | net   |         15 |           145 |          1301 |       11.15 |
| Not ranked  | uk    |         11 |           179 |          1777 |       10.07 |
| Not ranked  | org   |         17 |           146 |          1629 |        8.96 |
| Not ranked  | in    |         23 |           319 |          3990 |        7.99 |
| Not ranked  | to    |          5 |             3 |            68 |        4.41 |

## Q5 DRILL-DOWN, level 3: band -> TLD -> website (top 5 sites per band by unfav %,

`q5c_drill_band_tld_site` · 25 rows · 784 ms

| band_name   | tld    | domain               |   unfav_terms |   total_terms |   unfav_pct |
|:------------|:-------|:---------------------|--------------:|--------------:|------------:|
| Top 1K      | com    | steamcommunity.com   |           188 |           358 |       52.51 |
| Top 1K      | com    | go.com               |            83 |           244 |       34.02 |
| Top 1K      | com    | nvidia.com           |            34 |           103 |       33.01 |
| Top 1K      | com    | discordapp.com       |           113 |           346 |       32.66 |
| Top 1K      | com    | flickr.com           |           158 |           552 |       28.62 |
| 1K-10K      | gov    | irs.gov              |           337 |           719 |       46.87 |
| 1K-10K      | com    | hulu.com             |           150 |           350 |       42.86 |
| 1K-10K      | com    | qvc.com              |            92 |           244 |       37.7  |
| 1K-10K      | com    | zerogpt.com          |            60 |           167 |       35.93 |
| 1K-10K      | com    | siriusxm.com         |            44 |           128 |       34.38 |
| 10K-50K     | com    | xtemos.com           |            18 |            33 |       54.55 |
| 10K-50K     | com    | protonvpn.com        |            93 |           180 |       51.67 |
| 10K-50K     | com    | laurageller.com      |            15 |            30 |       50    |
| 10K-50K     | com    | steamgames.com       |           152 |           315 |       48.25 |
| 10K-50K     | com    | marcos.com           |            47 |           102 |       46.08 |
| 50K-100K    | com    | woo.com              |            84 |            99 |       84.85 |
| 50K-100K    | com    | drivereasy.com       |            14 |            23 |       60.87 |
| 50K-100K    | ca     | sheridancollege.ca   |            40 |            66 |       60.61 |
| 50K-100K    | net    | mp3cut.net           |            14 |            30 |       46.67 |
| 50K-100K    | com    | krishnaayurved.com   |            27 |            59 |       45.76 |
| Not ranked  | events | theconqueror.events  |            20 |            38 |       52.63 |
| Not ranked  | io     | deepbrain.io         |            67 |           129 |       51.94 |
| Not ranked  | com    | walmartmoneycard.com |            23 |            49 |       46.94 |
| Not ranked  | com    | mspy.com             |            27 |            59 |       45.76 |
| Not ranked  | com    | leovegasin.com       |           190 |           419 |       45.35 |
