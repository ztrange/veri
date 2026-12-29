**This is a retire-pins step.** A pin is a case the run wrote to hold the old code's behaviour.
The pins left at `HEAD`:

{{KEPT_PINS}}

A pin kept because it is the only case that notices how a moved caller uses the new component does
not fail the step's criterion. REJECT a listed pin when another case at `HEAD` already notices the
same use, naming that case, or when the pin only checks a behaviour of the component.
