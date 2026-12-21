"""Soak through the signed and unsigned 32-bit millisecond boundaries without restarting code.py.
Optional desktop check. Takes substantially longer than a one-hour regression.
"""
import sys
import fault_tests
from endurance import marks

def main():
    before=marks()
    day=86400000
    start=day*24
    end=start+day*27
    assert start<2**31<2**32<end
    observed=[]
    class LongClock(fault_tests.Clock):
        def __init__(self):
            super().__init__()
            self.t=start
            self.checkpoint=start+day
            observed.append(self)
    fault_tests.Clock=LongClock
    # The system harness provides the sleep function separately.
    # Report only once per virtual day via the harness's monotonic_ns clock.
    raw=LongClock.monotonic_ns
    def sampled(clock):
        if clock.t>=clock.checkpoint:
            print('Completed virtual day',(clock.checkpoint-start)//day,'at',clock.t,'ms.',file=sys.stderr,flush=True)
            clock.checkpoint+=day
        return raw(clock)
    LongClock.monotonic_ns=sampled
    try:
        fault_tests.system_test(27*24,seed=3032704)
    finally:
        fault_tests.Clock=LongClock.__bases__[0]
    got,=observed
    assert got.t>=end and got.checkpoint>end
    assert marks()==before
    print('PASS 648 simulated hours in one host run, no restart across 2^31 and 2^32 ms.')
    print('Mock peripherals and Python integers. Check actual CircuitPython runtime behavior on a device.')
if __name__=='__main__':main()
