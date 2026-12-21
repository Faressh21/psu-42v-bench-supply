#!/bin/bash
# runall.sh <fwname> <outcsv>
F=../fw/build/$1; : > $2.all
for s in S1 S2 S3 S4 S5 S6 S7 S8 S9; do ./hil $F.elf $F.nm $2.$s.csv "$s " | grep -v Loaded; tail -n +2 $2.$s.csv >> $2.all; done
