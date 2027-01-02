"""A stage name given once, ahead of the arguments of each call that takes it."""


class Stage:
    def __init__(self, name):
        self.name = name

    def at(self, call, *args, **kw):
        return call(self.name, *args, **kw)

    def rejected(self, reject, step_run, reason):
        reject(step_run, self.name, reason)
