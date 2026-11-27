# The Overtake Begins Before the Straight

*What building Race Energy Orchestrator taught me about Formula 1, limited energy, and the difference between a convincing dashboard and a convincing result.*

Imagine two cars leaving the same corner, close enough for the next straight to become a contest.

The car behind accelerates hard. The gap begins to close. For a few seconds, the move looks possible.

Then the closing speed fades.

The driver has not necessarily lifted. The engine has not necessarily developed a problem. In this imagined example, the electrical contribution can no longer sustain what the car is asking for.

The visible story is a failed overtake. The less visible story is an energy decision made earlier in the lap.

That is the question behind **Race Energy Orchestrator**. When should a hybrid race car spend electrical energy, recover it, or save it for something more valuable ahead?

I built REO as a Python-based strategy prototype using public lap telemetry, an energy model, and a web workspace. Building it also exposed a second problem: making a strategy look successful is much easier than demonstrating why it is useful.

## Power Is Not the Same as Energy

You do not need to know every F1 regulation to understand the trade-off.

A hybrid racing car carries an electrical energy budget as well as fuel. Its MGU-K, a motor-generator connected to the powertrain, can contribute propulsion and recover kinetic energy. Recovery replenishes the electrical store. Deployment spends that energy.

**Power is how quickly you spend. Energy is how much you have available.**

A high maximum power figure tells you little about how long that contribution can last.

The 2026 generation made this especially interesting. The FIA's original blueprint raised MGU-K power from 120 kW to 350 kW, removed the MGU-H, and introduced active aerodynamics alongside the revised power unit concept. Electrical deployment became a much larger part of the performance equation. [FIA's 2026 design announcement](https://www.fia.com/news/new-era-competition-fia-showcases-future-focused-formula-1-regulations-2026-and-beyond)

The FIA's April 2026 refinement announcement distinguished 350 kW deployment in key acceleration zones from a 250 kW limit elsewhere. REO simplifies this to a configurable global cap for its energy allocation experiments. [FIA's April 2026 refinements](https://www.fia.com/news/refinements-2026-fia-formula-1-regulations-agreed-all-stakeholders)

## Twelve Seconds That Explain the Problem

Consider an illustrative 12-second straight.

Using the prototype's settings, suppose the energy store contains 3.15 MJ. Subtract a 0.45 MJ finish reserve and a 0.10 MJ buffer, then apply the deployment efficiency.

```text
Available stored energy = 3.15 - 0.45 - 0.10 = 2.60 MJ
Deployment-side energy  = 2.60 * 0.96       = 2.496 MJ
```

At 350 kW, or 0.350 MJ per second, that budget lasts approximately **7.13 seconds**.

Spread evenly across 12 seconds, it supports approximately **208 kW**.

![Two illustrative power allocations spend the same 2.496 MJ. The first delivers 350 kW for 7.13 seconds, and the second delivers 208 kW for 12 seconds.](assets/medium/energy-budget.png)

*The shaded areas represent equal deployed energy. This illustration uses the prototype's energy settings and assumes zero regeneration and thermal derating.*

Neither calculation proves which allocation is faster. Using energy earlier may have benefits that an even spread misses. The point is that maximum power and sustainable power answer different questions.

Now add another straight after the next corner, a braking zone that might replenish energy, and a battery approaching its temperature limit.

The choice becomes a scheduling problem with physical constraints.

## The Dashboard Contradiction That Mattered

An early offline simulation put **0.000 seconds of realized clipping alongside a peak risk of 1.00**.

I could read the first number as "the problem is solved" and the second as "the problem is almost certain." The labels left too much for the reader to infer.

In REO, energy-related clipping records an unmet deployment request caused by an energy shortage. The current potential-risk indicator describes the share of upcoming demand the available energy and estimated recovery would leave uncovered. A controller can respond to that shortage by lowering its request before clipping occurs.

That led to a less comfortable realization. **A controller can avoid clipping by requesting almost no electrical power.** It may also give up useful acceleration.

I started asking what the strategy gave up to reduce clipping and what it preserved for later.

Deployment, its location on the lap, thermal constraints, and the finish reserve all belong in the comparison. A green number cannot carry that argument alone.

## From a Recorded Lap to a Decision

REO loads the selected driver's fastest lap from a FastF1 session and normalizes driving channels such as time, distance, speed, throttle, brake, and gear.

Track-feature rules identify straights, braking zones, acceleration sections, and corners. These give the controller a vocabulary for upcoming demand and recovery opportunities.

Two strategies then run through the same energy and thermal simulation.

- The **fixed map** requests power primarily from current driving conditions and track classification.
- The **predictive strategy** also considers remaining energy, future demand, estimated recovery, and a finish reserve.

The distinction is straightforward.

A fixed map asks, "What should I request here?"

The predictive strategy also asks, "What will that leave me with afterward?"

REO uses public lap telemetry as its input. The model estimates ERS deployment, battery state of charge, and battery temperature.

## How the Controller Looks Ahead

The default look-ahead horizon is 30 seconds. On long straights, the controller calculates the power it could sustain using the energy above its protected reserve and the estimated remaining duration.

```text
Requested power (kW) =
available energy (MJ) * deployment efficiency
/ remaining time (s) * 1000
```

The request is bounded by the configured power limit. Other rules adjust deployment for track conditions and reserve requirements, while braking conditions create opportunities for regeneration.

The implementation uses **rule-based look-ahead budgeting** under the internal identifier `predictive_mpc`. A numerical model predictive controller would choose a sequence of actions by optimizing an explicit objective subject to a system model and constraints on power, temperature, energy, and terminal state.

That makes the system easier to challenge. If it holds energy on a straight, the next question is which future demand or reserve requirement justified that choice.

## Keeping the Energy Account Honest

The simulation updates stored energy at each time step.

```text
E_next = E_now
         - P_deploy * dt / (1000 * efficiency_deploy)
         + P_regen * dt * efficiency_regen / 1000
```

Energy is in megajoules, power in kilowatts, and time in seconds. The efficiency terms account for losses.

Available energy, storage headroom, power caps, and temperature can constrain the power the model delivers. A simplified heating-and-cooling model tracks battery temperature. The simulation records thermal limiting separately from energy-related clipping.

Keeping those causes separate matters. Otherwise, the interface may call every power shortfall "clipping," obscuring whether the strategy ran short of energy or encountered a different constraint.

## A Decision You Can Interrogate

The current dashboard brings energy state, deployment, temperature, potential shortfall, and track segments into the same workspace. Its console replays model decisions for the selected lap.

![The current Race Energy Orchestrator dashboard using Charles Leclerc's 2026 Monaco race telemetry. It shows data provenance, the strategy comparison, a DEPLOY NOW decision, and a projected five-lap energy plan.](assets/medium/dashboard-current.jpg)

*The current dashboard is loaded with FastF1 telemetry from Charles Leclerc's lap 53 of the 2026 Monaco Grand Prix. The headline deltas, battery readings, deployment advice, and five-lap plan are model outputs.*

When the console shows `ENERGY HOLD`, I can compare the underlying deployment trace with the reserve and the track ahead. A command such as `THERMAL PROTECT` sends me to the modeled temperature and power limit. Each command gives me a place to look for evidence.

For a newcomer, this connects an abstract energy budget to a recognizable part of the lap. For a technical reader, it makes the policy available for scrutiny.

FastAPI serves the session views, while a process-local cache lets concurrent requests share the same load and simulation. The API reports when a real session is unavailable. Synthetic laps are generated separately for offline experiments.

## The Future Is Already in the File

Recorded-lap replay gives REO access to upcoming samples when estimating demand and recovery. A live controller would have to forecast them. Traffic, a different braking point, or a slower corner exit could invalidate that forecast.

Both strategies use the same reference speed trace. In a coupled vehicle simulation, different power would affect speed, arrival times, braking demand, and subsequent recovery.

The displayed lap-time result is a **proxy**. It applies configurable deployment benefits and loss terms to the reference lap time. The result describes what the model scores under those assumptions.

## What Would Convince a Skeptical Engineer?

A stronger comparison begins with fair energy accounting.

Starting both strategies at the same charge is necessary, but their ending reserves matter too. A faster-looking result may simply spend more of the resource. Matching terminal energy, or explicitly pricing the difference, would clarify the trade-off.

Then come sensitivity and uncertainty. Does the preferred strategy remain useful when recovery efficiency, temperature assumptions, or performance coefficients change? Does it still work when braking points and future recovery differ from the preview?

Finally, the policy needs evaluation on laps beyond those used to tune it, and eventually against suitable measured energy channels or a validated coupled simulator.

## Back to the Straight

Return to those two cars leaving the corner.

The moment looks immediate. Accelerate, close the gap, make the move.

But the electrical contribution carries a history. Energy was spent earlier. Some was recovered. A reserve was protected or consumed. Temperature evolved.

Race Energy Orchestrator makes a simplified version of that history visible.

Building it changed the question I ask when a driver accelerates out of a corner. How much of that electrical contribution can the car still count on at the other end of the straight?

The overtake may happen on the straight.

**The energy decision begins before it.**
