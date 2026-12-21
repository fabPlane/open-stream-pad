"""Vary the time at which a physical press lands within a poll. Host simulation only."""
from gesture_test import trial
from itertools import product
from math import ceil
total=0
for delay in (500,0,1075,2173):
    n=0
    for index,locked,duration,bounce in product(range(3),(False,True),(850,2700,3000),(False,True)):
        for offset in range(0,3000+delay,10):
            trial(index,2500,duration,locked,delay,offset,bounce)
            n+=1
    assert n==36*ceil((3000+delay)/10)
    total+=n
    print('PASS U3 delay %d us, %d input phases at ten-microsecond spacing, %d cases.'%(delay,ceil((3000+delay)/10),n),flush=True)
print('PASS %d gestures. No accidental lock change or USB command, one restart for each long hold.'%total)
