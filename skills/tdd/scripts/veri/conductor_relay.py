"""The conductor's stream relay: the child's stdout to the terminal, and into the result collectors."""
import os

from leaf_log import result_records, result_text


def relay(stream, terminal, collectors):
    for raw in stream:
        try:
            os.write(terminal, raw)
        except OSError:
            collectors.unread.append(True)
        text = result_text(raw)
        if text is not None:
            collectors.results.append(text)
        collectors.records.extend(result_records([raw.decode(errors="replace")]))
