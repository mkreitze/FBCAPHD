# import percSame
# import sharedSame
import  collage
import libFBCARun
import sys
import numpy as np
import matplotlib.pyplot as plt
import h5py

from userInput import W, H, S, SMAT, COLOURS, NEIGHBOURHOOD # for general FBCA running
from userInput import GENS, STARTX, RADIUSOFPROJECTION, GRANULARITY, VISUALIZEOUTPUT # for behaviour work
EXACTSAME = True

fileName = sys.argv[1] # when commanded as python3 fullAnalysis.py mooreGran1
# fileName = mooreGran1
outputFile = sys.argv[2] # when commanded as python3 fullAnalysis.py mooreGran1 mooreGran1Outputs
# outputFile = mooreGran1
visualizeOutput = VISUALIZEOUTPUT

scoreMatrices = libFBCARun.readScoreMatricies(fileName) # load the score matrices from userInput.txt
with h5py.File(f"{outputFile}.h5", "w") as f:
    for i,sm in enumerate(scoreMatrices):
        print(sm)
        FBCAOutput = libFBCARun.runFBCA(S, sm, h = H, w = W, neighbourhood = NEIGHBOURHOOD, steps=GENS, 
                                        show = False, showFinal = visualizeOutput, filename = f"{outputFile}Im_{i}", colours = COLOURS, fixedRNG = True)
        f.create_dataset(f"{i}", data=FBCAOutput)
if VISUALIZEOUTPUT:
    collage.makeCollage(f"{outputFile}Im_")

# if EXACTSAME:
    