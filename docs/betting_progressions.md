# Monte Carlo evaluation of betting progressions in blackjack

Martingale, D'Alembert and Fibonacci staking raise the probability of ending a session ahead, but they also create a real chance of losing the whole bankroll, and they leave the expected loss per unit staked exactly where it was. This note proves the last claim with the optional stopping theorem, states the conditions it needs, and checks all three claims by simulation.

Code: [`casino_quant/progressions.py`](../casino_quant/progressions.py), [`casino_quant/sessions.py`](../casino_quant/sessions.py), [`experiments/betting_progressions.py`](../experiments/betting_progressions.py). Tests: [`tests/test_progressions.py`](../tests/test_progressions.py).

## 1. Setup

Each round is played with basic strategy under the default rules (6 decks, dealer stands on soft 17, blackjack pays 3:2, peek, double after split, split to 4 hands, no surrender). Let $X_t$ be the net result of round $t$ per unit of initial stake. Because a hand can be split into at most 4 hands and each can be doubled,

$$|X_t| \le 4 \cdot 2 = 8 .$$

Let $\mathcal F_t = \sigma(X_1, \dots, X_t)$ be the information after round $t$. The bettor starts with wealth $W_0$, uses a minimum bet $m$ as the unit, and in round $t$ stakes $b_t \ge 0$. Wealth evolves as

$$W_t = W_{t-1} + b_t X_t = W_0 + \sum_{s=1}^{t} b_s X_s .$$

The four staking rules, with stake $b_t = m \cdot c(k_{t-1})$ capped at current wealth, $b_t = \min\{m\,c(k_{t-1}),\, W_{t-1}\}$:

| Rule | Multiplier $c(k)$ | After a loss | After a win | After a push |
| --- | --- | --- | --- | --- |
| Flat | $1$ | $k$ | $k$ | $k$ |
| Martingale | $2^k$ | $k+1$ | $0$ | $k$ |
| D'Alembert | $k+1$ | $k+1$ | $\max(k-1,0)$ | $k$ |
| Fibonacci | $F_k$ with $F_0=F_1=1$ | $k+1$ | $\max(k-2,0)$ | $k$ |

A round is a win if $X_t>0$ and a loss if $X_t<0$. A session stops at

$$\tau = \min\{\, t :\ W_t < m \ \text{ or } \ W_t - W_0 \ge G \ \text{ or } \ t = N \,\},$$

where $G$ is the profit target and $N$ the maximum number of rounds. Ruin means $W_\tau < m$. A session is a win if $W_\tau > W_0$.

## 2. Expected loss per unit staked does not depend on the progression

**Claim.** Under assumptions A1 to A3 below, for every staking rule

$$\mathbb E\!\left[W_\tau - W_0\right] = \mu \,\mathbb E\!\left[\sum_{t=1}^{\tau} b_t\right], \qquad \text{so} \qquad \frac{\mathbb E[\text{profit}]}{\mathbb E[\text{total staked}]} = \mu = \mathbb E[X_1].$$

**Assumptions.**

- A1. $\mathbb E[X_t \mid \mathcal F_{t-1}] = \mu$ for every $t$. This holds with a continuous shuffling machine: the shoe is reshuffled before every round, so $X_t$ is independent of $\mathcal F_{t-1}$ and has the same law as $X_1$. Basic strategy does not depend on the stake, and doubles and splits are always taken when the chart says so, so the law of $X_t$ does not depend on $b_t$. This is a modelling choice: a player near ruin who doubles is assumed to cover the extra stake, so $W_\tau$ can fall below $0$, but never below $W_{\tau-1} - 8 b_\tau$.
- A2. $b_t$ is $\mathcal F_{t-1}$-measurable. Every rule in the table chooses its stake from past results only, and the cap $\min\{\cdot, W_{t-1}\}$ also uses only the past.
- A3. $\tau$ is a stopping time bounded by $N$. The event $\{\tau \ge t\}$ depends only on $W_0, \dots, W_{t-1}$, so it lies in $\mathcal F_{t-1}$, and $\tau \le N$ by construction.

**Proof.** Define

$$M_t = \sum_{s=1}^{t} b_s \,(X_s - \mu), \qquad M_0 = 0 .$$

Step 1, integrability. Since $b_s \le W_{s-1}$ and $|X_s| \le 8$, we get $W_s \le W_{s-1} + 8 W_{s-1} = 9 W_{s-1}$, hence $0 \le b_s \le W_{s-1} \le 9^{s-1} W_0$. Then

$$|M_t| \le \sum_{s=1}^{t} b_s\,(|X_s| + |\mu|) \le \sum_{s=1}^{t} 9^{s-1} W_0 \cdot 9 = W_0\,\frac{9^{t+1}-9}{8} < \infty ,$$

so $M_t$ is bounded for each fixed $t$, and in particular $\mathbb E|M_t| < \infty$.

Step 2, martingale property. Using A2 to take $b_t$ out of the conditional expectation and then A1,

$$\mathbb E[M_t - M_{t-1} \mid \mathcal F_{t-1}] = \mathbb E[b_t (X_t - \mu) \mid \mathcal F_{t-1}] = b_t\left(\mathbb E[X_t \mid \mathcal F_{t-1}] - \mu\right) = b_t(\mu - \mu) = 0 .$$

So $(M_t)$ is a martingale with respect to $(\mathcal F_t)$.

Step 3, optional stopping. The optional stopping theorem in its bounded form says: if $(M_t)$ is a martingale and $\tau$ is a stopping time with $\tau \le N$ almost surely for a constant $N$, then $\mathbb E[M_\tau] = \mathbb E[M_0]$. Both conditions hold by Step 2 and A3, so

$$\mathbb E[M_\tau] = 0 .$$

Step 4, conclusion. Writing $M_\tau$ out,

$$0 = \mathbb E\!\left[\sum_{t=1}^{\tau} b_t X_t\right] - \mu\,\mathbb E\!\left[\sum_{t=1}^{\tau} b_t\right] = \mathbb E[W_\tau - W_0] - \mu\,\mathbb E\!\left[\sum_{t=1}^{\tau} b_t\right].$$

Total staked is at least $b_1 = m > 0$, so its expectation is positive and we may divide, which gives the claim. $\blacksquare$

The bound on $\tau$ matters. For Martingale with unlimited wealth and no round limit, $\tau$ = first win is finite almost surely but not bounded, the increments are not uniformly bounded, and the "guaranteed +1 unit" conclusion $\mathbb E[W_\tau - W_0] = 1$ is exactly what a careless use of optional stopping would give. A finite bankroll restores the conditions and the guarantee disappears.

What the progression does change is the distribution of profit: total staked, the probability of ending ahead, and the probability of ruin. Since $\mu<0$, a rule that stakes more in expectation also loses more per session in expectation, even though it loses the same amount per unit staked.

## 3. Why the session win rate goes up

Take Martingale with $W_0 = 100$, $m = 1$, $G = 10$. A cycle is a run of losses ended by a win. Ignoring pushes and treating every decisive round as paying even money, a cycle that ends in a win after $j$ losses nets

$$2^j - (1 + 2 + \dots + 2^{j-1}) = 2^j - (2^j - 1) = 1$$

unit. After $j$ losses the bettor has lost $2^j - 1$ units, so the next full bet $2^j$ is affordable while $2^j \le 100 - (2^j - 1)$, that is $2^{j+1} \le 101$, that is $j \le 5$. After 6 losses the loss is $63$, wealth is $37$, the 7th bet is capped at $37$, and losing it ends at $0$. So a cycle ends in ruin exactly when 7 decisive rounds in a row are lost. In general the number of losses that ruins a cycle is $\lfloor \log_2(W_0 + 1) \rfloor + 1 = \lfloor \log_2 101 \rfloor + 1 = 6 + 1 = 7$, and the same holds for every cycle of the session, because wealth at the start of a cycle stays in $[100, 109]$ and $\lfloor \log_2 w \rfloor = 6$ for $w \in [101, 110]$.

From 1,000,000 simulated rounds with a continuous shuffler (seed 11, reproduced by `python experiments/house_edge.py --mode frequencies`, output in [`results/round_frequencies.json`](../results/round_frequencies.json)), a round is won with frequency $0.43300$, lost with $0.47941$ and pushed with $0.08760$. Conditional on a decisive round, the probability of a loss is

$$q = \frac{0.47941}{0.47941 + 0.43300} = 0.52543 .$$

The mean net result of the same run is $-0.00535$ with standard error $1.155 / \sqrt{10^6} = 0.00116$. It differs from the estimate $\hat\mu = -0.00386$ of Section 4, which uses twelve times as many rounds, by $0.00149 / 0.00116 \approx 1.3$ standard errors, so the two are consistent.

A cycle fails with probability $q^7 = 0.52543^7 = 0.01106$. Reaching $G = 10$ needs about 10 successful cycles, so

$$\mathbb P(\text{session win}) \approx (1 - q^7)^{10} = 0.98894^{10} \approx 0.8948 ,$$

against a measured $0.8923$ in the simulation below. This is an approximation, because blackjack wins pay $1.5$ or $2$ units on naturals and doubles and losses on doubles cost $2$ units, and because it counts a cycle whose capped 7th bet wins as a success. In that case wealth is $37 + 37 = 74$, the progression restarts, and the cycle has lost $26$ units instead of gaining one. This happens with probability $q^6(1 - q) = 0.02104 \times 0.47457 = 0.00999$ per cycle, about as often as ruin itself. The approximation still explains the size of the effect. Flat betting ends ahead in only $63\%$ of sessions: with $\mu<0$ and a per-round standard deviation of about $1.155$, a flat bettor has no mechanism that turns most sessions into small wins. The rare failed cycle costs the whole bankroll of 100 units against a typical gain of 10, which is how a higher win rate and an unchanged negative edge fit together.

## 4. Simulation

`experiments/betting_progressions.py` draws one matrix of round results $X_{s,t}$ for $s = 1, \dots, S$ sessions and $t = 1, \dots, N$ rounds and runs every staking rule on the same matrix. Using common random numbers makes the comparison between rules much sharper than independent runs would, because all rules see the same cards.

The return per unit staked is estimated by the ratio $\hat R = \sum_s Y_s / \sum_s Z_s$ with $Y_s$ the profit and $Z_s$ the total staked of session $s$. By the delta method its standard error is

$$\operatorname{se}(\hat R) = \frac{\operatorname{sd}\!\left(Y_s - \hat R\, Z_s\right)}{\sqrt{S}\;\bar Z} .$$

Win and ruin rates are binomial proportions with standard error $\sqrt{\hat p(1-\hat p)/S}$.

## 5. Results

Configuration: $S = 40{,}000$ sessions of at most $N = 300$ rounds, $W_0 = 100$ units, target $G = 10$ units, seed 2025, so $12{,}000{,}000$ simulated rounds per run. Full output: [`results/betting_progressions.md`](../results/betting_progressions.md) and [`results/betting_progressions.csv`](../results/betting_progressions.csv).

![Betting progressions](../results/betting_progressions.png)

Continuous shuffle (assumption A1 holds):

| Strategy | Session win rate | Ruin rate | Mean profit (units) | Mean staked (units) | Return per unit staked (95% CI) |
| --- | --- | --- | --- | --- | --- |
| Flat | 0.6297 | 0.0000 | -0.696 | 181.9 | -0.00383 [-0.00466, -0.00299] |
| Martingale | 0.8923 | 0.1077 | -0.213 | 73.6 | -0.00289 [-0.00775, 0.00197] |
| D'Alembert | 0.8917 | 0.1083 | -0.466 | 124.2 | -0.00375 [-0.00653, -0.00098] |
| Fibonacci | 0.9014 | 0.0976 | -0.121 | 104.3 | -0.00116 [-0.00439, 0.00206] |

The edge of a single unit bet over all $12{,}000{,}000$ rounds is $\hat\mu = -0.00386$, 95% CI $[-0.00451, -0.00321]$.

Reading the table against the three claims:

1. Session win rate rises from $0.630$ (flat) to $0.892$ to $0.901$. With $S = 40{,}000$ the standard error of each rate is at most $\sqrt{0.25/40{,}000} = 0.0025$, so the gap of about $0.26$ is more than 100 standard errors.
2. Ruin rate rises from $0$ to about $0.10$ to $0.11$: roughly one session in ten loses the whole bankroll, against a typical win of 10 units.
3. Every confidence interval for the return per unit staked contains $\hat\mu = -0.00386$, as Section 2 predicts. The intervals for the progressions are wider than for flat betting because a few very large stakes dominate the ratio, which is itself a symptom of the risk they take.

Mean profit per session is smaller in absolute value for the progressions only because they stake less in total before stopping: $-0.00386 \times 73.6 = -0.284$ for Martingale against $-0.00386 \times 181.9 = -0.702$ for flat, both consistent with the measured means $-0.213$ (standard error $0.183$) and $-0.696$ (standard error $0.079$).

Six-deck shoe with 75% penetration (assumption A1 no longer holds exactly, because stakes depend on past cards and past cards change the composition of the shoe): [`results/betting_progressions_shoe.md`](../results/betting_progressions_shoe.md). The conclusions are unchanged: win rates $0.626$ to $0.900$, ruin rates $0$ to $0.107$, and every return per unit staked interval contains the single-bet edge $-0.00411$. The dependence between a progression and the shoe composition is too weak to detect at this sample size.

## 6. Limitations

- Doubles and splits are always financed, so a session can end below zero; the worst simulated session ended about 170 units below zero. A player who is forced to skip doubles near ruin would also have a slightly worse $\mu$ in those rounds, which breaks A1.
- There is no table maximum. A table limit would cut Martingale's recovery sequence earlier and raise its ruin rate.
- The intervals for Martingale and Fibonacci are wide relative to $|\mu|$. They are consistent with the theorem, which is proved exactly in Section 2; the simulation checks the theorem rather than establishing it.

## 7. Reproduce

```
pip install -r requirements.txt
python experiments/betting_progressions.py
python experiments/betting_progressions.py --shoe
```

Both runs take about four to six minutes each on a laptop.
