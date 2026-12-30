**This is a retire-pins step.** A pin is a case the run wrote to hold the old code's behaviour.
The pins left at `HEAD`:

{{KEPT_PINS}}

Keeping a listed pin does not fail the step's criterion when it is the only case that notices how a
moved caller uses the new component. REJECT the step for a listed pin when another case at `HEAD`
already notices the same use, and name that case. REJECT it too for a listed pin that only checks a
behaviour of the component.
