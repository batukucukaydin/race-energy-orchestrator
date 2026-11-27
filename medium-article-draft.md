# Energy Is a Lap-Long Budget: Inside Race Energy Orchestrator

*How a telemetry-driven prototype makes hybrid race energy decisions easier to inspect, compare, and question.*

On a long straight, deploying more electrical energy can look like an easy call. The harder question is what that decision leaves for the next straight, the next braking zone, and the end of the lap. Regeneration, battery temperature, and a finish reserve all shape the answer.

**Race Energy Orchestrator (REO)** is a project I built to make that trade-off visible. It compares a fixed deployment map with a predictive strategy, then shows the decisions and modeled consequences in one engineering workspace. It is a decision-support prototype, not a team control system or a connection to a live race car.

## Energy is a budget carried around the lap

A useful way to think about ERS is as an energy budget. Spend too much early, and a higher-value opportunity later may arrive with less energy available. Hold back everywhere, and the car may miss useful acceleration. Braking can recover energy, while battery temperature can constrain both deployment and regeneration.

REO compares two strategies on the same selected lap:

- **Fixed map** requests power based on the current track segment, throttle, braking, and inferred aero mode.
- **Predictive strategy** also looks ahead to long straights and protects energy for future demand and the finish reserve.

On a long straight, the predictive strategy spreads available energy across the remaining duration rather than requesting maximum power throughout. The question becomes not only “How much energy is left?” but also “Where is it most useful?”

## From telemetry to a decision

The pipeline starts with a selected driver's fastest lap from FastF1. Time, distance, speed, throttle, brake, and gear are normalized and cleaned. Track-feature rules then classify parts of the lap, such as straights, braking zones, acceleration sections, and corners. Those features help estimate demand ahead.

Both strategies pass through the same energy and thermal simulation. It compares requested deploy and regeneration power with energy, capacity, efficiency, and temperature limits. The resulting lap traces contain delivered power, state of charge, temperature, and clipping or thermal-limit events. REO derives comparative metrics and operator decisions from those traces.

A separate FastAPI backend serves the data to the web interface. The Dashboard summarizes the strategy comparison; Telemetry lets users filter and inspect samples; the Guide explains the decision logic and model boundaries. Selecting a point on a chart, track-energy segment, or decision timeline focuses the corresponding moment in the console.

The console does not stream a live race. It replays decisions calculated from the loaded lap. “Live” describes the presentation of the decision feed, not a real-time connection to a car.

## Reading clipping and temperature separately

If energy shortfall and temperature constraints are blended together, it becomes difficult to understand why a recommendation was made. In REO's simulation, **clipping** means requested deployment could not be delivered because there was not enough available energy. Thermal power limiting is tracked separately.

**Potential clipping risk** is also distinct from clipping that has already happened. It indicates the share of upcoming energy demand that current energy and estimated recovery may not cover. It is an energy-shortfall indicator, not a calibrated probability of failure. The dashboard is designed to keep realized clipping, future risk, and thermal limiting separate.

## What “predictive MPC” means in this project

The strategy's internal code name is `predictive_mpc`, but the current implementation does not solve a numerical model predictive control optimization problem. It uses rule-based look-ahead budgeting: it considers upcoming long-straight demand and the energy reserve when choosing a deployment request.

That distinction matters. A rule-based prototype can make assumptions visible and help compare strategies. Its name alone does not imply mathematical optimization or validation in a real car. A future optimization-based controller would need a clearly defined objective, constraints, real system channels, and its own validation.

## Where measured data ends

One of REO's central design choices is to distinguish source telemetry from model estimates. FastF1 supplies the selected lap's public speed and driving channels. State of charge, ERS deployment and regeneration, battery temperature, clipping risk, and lap-time impact are outputs of the model applied to those inputs.

Track segments and aero modes are inferred categories, not measurements from vehicle actuators. Lap-time gain is a configurable model comparison, not a time saving measured on track. Control score and stint-plan confidence are heuristic indicators, not statistical guarantees.

The live API does not silently replace unavailable telemetry with a synthetic lap. A configured future event returns `409`; unavailable FastF1 data returns `503`. Synthetic laps are available separately for explicit offline reports and scenario experiments.

## From one lap to a stint

The stint planner projects an energy budget across **3 to 10 laps**, with five as the default. It uses the selected lap as a representative lap and schedules `BUILD`, `NORMAL`, `ATTACK`, `RECOVER`, or `COOL` modes. The plan tracks target state of charge, deployment budget, and thermal state within the model's bounds.

These are projections, not measurements of future race laps. Their value is in making trade-offs easier to discuss: what might an attack lap do to the finish reserve or the energy available on the following lap?

## A small backend decision with a large effect

The dashboard requests several views of the same session: summary metrics, a lap trace, and individual decisions. Recomputing the same session for each endpoint would waste work. REO caches sessions by year, track, session, and driver, and lets simultaneous requests share the same load and simulation. A slow request for a new session does not block reads for an already cached one.

Caching is not only about speed here. It also helps every panel stay anchored to the same session selection, which is part of making the analysis consistent.

## The next step is validation

REO is most useful when its outputs are clear about what they represent. The next engineering step is to compare configurable assumptions with real ERS and battery channels when those signals are available, then measure the conditions under which the model is useful.

An energy dashboard should do more than issue a command. It should show which observations informed it, which values are estimates, and how the decision could affect the rest of the lap. Race Energy Orchestrator is a prototype for exploring those questions with public telemetry and explicit model assumptions.
