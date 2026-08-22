# P4-1: Sell Timing Baseline Audit

**Command:** `uv run python docs/research/sim_priority4_sell_audit.py`
**Scenario:** 8 seeds, `pass` vs `mirror` arms.

## ARM: MIRROR

### TABLE A: Do we ever actually glut?
```text
Product      Min(I-I0)  Med(I-I0)  Max(I-I0)  % turns at $1  
MELON        -11        122        159        4.2%
MILK         -366       -58        11         0.0%
WOOL         -589       -44        11         0.0%
EGG          -480       -43        0          0.0%
WHEAT        -623       -3         106        0.0%
CARROT       -184       55         121        0.0%
FERTILIZER   0          26         278        0.0%
```

### TABLE B: What do we realize?
```text
Product      Base Price   Realized $/unit Total Vol 
MELON        $250         $167.64         948       
MILK         $160         $254.32         834       
WOOL         $200         $244.52         182       
EGG          $50          $0.00           0         
WHEAT        $25          $27.00          1615      
CARROT       $35          $27.40          526       
FERTILIZER   $100         $75.16          1012      
```

### TABLE C: How much is mistimed? (hour % 4 == 0)
```text
Product      % Vol Mistimed  Est. $ Cost    
MELON         15.9%          $0.00          
MILK          22.3%          $273.00        
WOOL          46.7%          $15.00         
EGG            0.0%          $0.00          
WHEAT          8.2%          $80.00         
CARROT        24.3%          $72.00         
FERTILIZER    25.6%          $0.00          
```

### TABLE D: How much sells unfloored? (days < 15)
```text
Product      Vol < d15    Realized $/unit
MELON        576          $214.94        
MILK         48           $236.00        
WOOL         0            $0.00          
EGG          0            $0.00          
WHEAT        1024         $23.71         
CARROT       502          $27.57         
FERTILIZER   114          $97.42         
```

### TABLE E: What does liquidation realize? (days >= 25)
```text
Product      Vol >= d25   Realized $/unit
MELON        363          $94.23         
MILK         375          $255.33        
WOOL         117          $244.43        
EGG          0            $0.00          
WHEAT        0            $0.00          
CARROT       0            $0.00          
FERTILIZER   358          $59.02         
```

## ARM: PASS

### TABLE A: Do we ever actually glut?
```text
Product      Min(I-I0)  Med(I-I0)  Max(I-I0)  % turns at $1  
MELON        -11        53         97         0.0%
MILK         -447       -94        0          0.0%
WOOL         -548       -21        0          0.0%
EGG          -300       -37        0          0.0%
WHEAT        -766       -72        39         0.0%
CARROT       -322       -1         51         0.0%
FERTILIZER   0          17         151        0.0%
```

### TABLE B: What do we realize?
```text
Product      Base Price   Realized $/unit Total Vol 
MELON        $250         $229.84         942       
MILK         $160         $283.40         912       
WOOL         $200         $240.06         183       
EGG          $50          $0.00           0         
WHEAT        $25          $31.00          1523      
CARROT       $35          $31.85          522       
FERTILIZER   $100         $86.75          1068      
```

### TABLE C: How much is mistimed? (hour % 4 == 0)
```text
Product      % Vol Mistimed  Est. $ Cost    
MELON         21.7%          $0.00          
MILK          23.4%          $207.00        
WOOL          39.3%          $17.00         
EGG            0.0%          $0.00          
WHEAT          9.4%          $114.00        
CARROT        18.4%          $48.00         
FERTILIZER    28.3%          $0.00          
```

### TABLE D: How much sells unfloored? (days < 15)
```text
Product      Vol < d15    Realized $/unit
MELON        576          $247.27        
MILK         48           $246.12        
WOOL         0            $0.00          
EGG          0            $0.00          
WHEAT        965          $27.34         
CARROT       506          $31.76         
FERTILIZER   141          $98.30         
```

### TABLE E: What does liquidation realize? (days >= 25)
```text
Product      Vol >= d25   Realized $/unit
MELON        12           $173.50        
MILK         387          $298.74        
WOOL         130          $240.40        
EGG          0            $0.00          
WHEAT        0            $0.00          
CARROT       0            $0.00          
FERTILIZER   362          $77.98         
```

## Analysis & Decisions (P4-1 → P4-2)

**Rule 6 Trigger (MILK mistiming cost):** Plan §2.5 estimated a ~$130 ceiling for milk mistiming. Table C (Mirror) shows an estimated cost of $273. This is >2x the estimate, triggering Rule 6. **Explanation:** The $130 estimate assumed ~300 units of milk volume. The measured mirror volume is 834 units (~2.8x higher) because both players are contributing to the shared market. The per-unit cost remains bounded exactly as derived; the variance is entirely in the volume assumption. This is harmless but recorded here per rule 6.

**P4-2 (Shop-phase alignment) Decision: NO-GO.** The total mistimed cost across all premium goods in the mirror arm is $0 (melon) + $273 (milk) + $15 (wool) + $80 (wheat) + $72 (carrot) + $0 (fert) = $440. This is below the $500 threshold stated in the plan's decision bar. P4-2 is definitively a NO-GO and will not be implemented.

**P4-3 Hypothesis Check:** Plan §2.6 hypothesized that melon's early unfloored cycle (days <15) was a problem. Table D shows melon realizing $214.94 (mirror) and $247.27 (pass) on days <15, which is very close to its $250 base price. Conversely, Table E shows melon realizing only $94.23 on days >=25 (liquidation), completely crashing below its floor. The evidence refutes the P4-3 early-dump hypothesis and strongly supports P4-4: late liquidation is the actual cause of the price crash.

## P4-4: LIQUIDATION_DAY Sweep

**Command:** `uv run python docs/research/sim_priority4_liquidation_day.py`
**Scenario:** 8 seeds, `pass` vs `mirror` arms. Sweeping `LIQUIDATION_DAY` (22, 25, 27).

> **This section was measured twice. The first measurement had a bug that inflated the
> result; the numbers below are the corrected, independently-verified ones. Both passes
> are kept, in order, rather than silently replaced — CLAUDE.md rule 6/9's own precedent
> in this project.**

### First measurement (2026-08-19) — later found not to reproduce

```text
Reference (LIQUIDATION_DAY=25, shipped): pass $68,221 (sd $4,874); mirror $49,834 (sd $3,311, worst $43,898); health 0/0

=== ARM: mirror (DECISIVE) ===
  LIQUIDATION_DAY=25       mean=$  49834 sd=$  3311 worst=$  43898 plost=0 alost=0
  LIQUIDATION_DAY=22       mean=$  50620 sd=$  3394 worst=$  44362 plost=0 alost=0
  LIQUIDATION_DAY=27       mean=$  48696 sd=$  3210 worst=$  43162 plost=0 alost=0

=== ARM: pass  ===
  LIQUIDATION_DAY=25       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
  LIQUIDATION_DAY=22       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
  LIQUIDATION_DAY=27       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
```

On this evidence, the session decided **GO on LIQUIDATION_DAY = 22** (+$786 mirror mean,
health 0/0) and shipped it to `agent/constants.py`. **That decision was reverted the same
day**, once a later session re-verified it (below).

### The bug, found by re-verification

The script computing the table above overrode `intent.sell_floor` via
`dataclasses.replace` inside a wrapper, reading the live `constants.LIQUIDATION_DAY` as
the "native vs. overridden" day boundary. `agent/portfolio.py` caches
`_LIQUIDATION_DAY = constants.LIQUIDATION_DAY` at **module import time**, not on every
call — so the moment `constants.py` shipped 22, the override's own boundary logic (still
reading the live, now-changed value) silently corrupted itself, and any future re-run of
the script would reproduce a *different, wrong* pair of numbers ($48,698 / $49,979 /
$48,715) than the ones recorded above.

That alone would just be a re-run hygiene problem. Tracing it further turned up something
worse: **even in the original, self-consistent run** (script executed while
`constants.py` still held 25, before shipping), the `dataclasses.replace` reconstruction
does not faithfully reproduce what genuinely changing the constant would have produced.
Verified directly — a day-by-day trace (seed 1, mirror) shows both players' own money and
`sell_floor` schedules matching *exactly* through day 22 between the override and a true
clean run, then the **opponent's** money diverging starting day 23 even though the
override's `sell_floor` output was, field for field, identical to what a true
`LIQUIDATION_DAY=22` run produces. Mirror self-play runs the identical policy for both
seats, and whatever small residual difference the override leaves compounds over the
following week.

**The actual fix:** monkeypatch the cached module attribute directly —
`portfolio._LIQUIDATION_DAY = candidate_value` — before calling the unmodified
`portfolio.decide()`. Verified to reproduce the true 25-baseline **to the dollar, per
seed** (`[50756, 46729, 43898, 49181, 55836, 51770, 51095, 49408]` both ways). The script
was rewritten around this and no longer depends on `constants.LIQUIDATION_DAY`'s live
value at all — its own docstring carries this account in full.

### Corrected results (re-verified, `sim_priority4_liquidation_day.py` as currently committed)

```text
=== ARM: mirror (DECISIVE) ===
  LIQUIDATION_DAY=25       mean=$  49834 sd=$  3311 worst=$  43898 plost=0 alost=0
  LIQUIDATION_DAY=22       mean=$  49979 sd=$  3489 worst=$  43769 plost=0 alost=0
  LIQUIDATION_DAY=27       mean=$  49945 sd=$  3316 worst=$  43990 plost=0 alost=0

=== ARM: pass  ===
  LIQUIDATION_DAY=25       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
  LIQUIDATION_DAY=22       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
  LIQUIDATION_DAY=27       mean=$  68221 sd=$  4874 worst=$  61852 plost=0 alost=0
```

### Analysis & Decision (P4-4, corrected): NO-GO — reverted to LIQUIDATION_DAY = 25

**+$145 (22) and +$111 (27) against an 8-seed mirror sd of ~$3,300-3,500 is noise, not a
finding** — the effect is 23-30x smaller than the sample's own spread, nowhere near
separable at 8 seeds. **22's shipped candidate also fails W2g's own distribution clause on
a careful read:** its worst seed ($43,769) is *below* the unmodified baseline's
($43,898), and its sd ($3,489) is the highest of the three. The original "+$786, decisive"
read would not have survived that clause either, had the bug not inflated it past casual
scrutiny. `agent/constants.py` reverted `LIQUIDATION_DAY` to **25** the same day, with the
full account (both measurements) written into its evidence block rather than only the
corrected one. **Priority 4 is closed, NO-GO on P4-4, no code shipped.** Re-test only with
a materially larger seed count or a different mechanism — not on this evidence.
