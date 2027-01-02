Copy the file aside with `cp <file> <file>.orig` before
the mutation and put it back with `mv <file>.orig <file>` after.
Run the tests of such a mutation as `timeout -k 10 {{BREAK_TIMEOUT}} <command>`. If the same command takes longer on
the unchanged code, use twice that time in place of that number. An exit of 124 or 137 (time ran out) counts as a
red test.
