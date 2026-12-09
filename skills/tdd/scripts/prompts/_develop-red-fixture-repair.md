**This step repairs a fixture.** The script under test is correct; the defect is in the fixture,
stub or helper the step names, in the fixture file it names. Write only a case that exercises that
fixture and goes red because of the fixture defect; it must pass against the unchanged script under
test once the fixture is repaired. Do not write a behaviour case that needs a production change:
that case belongs to the original step.
