
import numpy as np
import matplotlib.pyplot as plt
import re
from PIL import Image
from scipy.signal import convolve2d
from numpy.lib.stride_tricks import sliding_window_view
from pathlib import Path
from userInput import W, H, S, SMAT, COLOURS, NEIGHBOURHOOD # for general FBCA running
from userInput import GENS, STARTX, RADIUSOFPROJECTION, GRANULARITY # for behaviour work

def loadParams(filename):
    with open(filename, "r") as f:
        lines = [line.strip() for line in f if line.strip()]

    # First three entries must be integers
    h = int(lines[0])
    w = int(lines[1])
    gens = int(lines[2])

    # Remaining lines form the float matrix
    sMat = np.array(
        [[float(x) for x in line.split()] for line in lines[3:]],
        dtype=float
    )
    s = sMat.shape[0]  
    print(h, w, gens, sMat, s)
    return h, w, gens, sMat, s

def render(fbcaCur, colourMap = COLOURS, filename="output.png",save=True):
    # Create an empty image
    rgb_image = colourMap[fbcaCur]
    img = Image.fromarray(rgb_image)
    if save:
        img.save(filename)
    return img

def initFBCA(fbcaCur,stateNum = S, fixedRNG = False):
    if fixedRNG:
        rng = np.random.default_rng(seed=1)
    else:
        rng = np.random.default_rng()
    fbcaCur = rng.integers(0, stateNum, size=fbcaCur.shape, dtype=np.uint8)
    return fbcaCur

# input: current FBCA state grid, number of states
# output: counts of each state of the neighbourhood of each cell
def computeNeighbourCounts(fbcaCur, S,neighbourhood=NEIGHBOURHOOD):
    kernel = neighbourhood.astype(np.uint8)

    counts = np.zeros(
        (S, *fbcaCur.shape),
        dtype=np.uint8
    )

    for s in range(S):
        mask = (fbcaCur == s).astype(np.uint8)

        counts[s] = convolve2d(
            mask,
            kernel,
            mode="same",
            boundary="wrap"
        )

    return counts


def getFinalScores(fbcaCur, S, sMat, neighbourhood = NEIGHBOURHOOD):
    counts = computeNeighbourCounts(fbcaCur, S, neighbourhood)
    allScores = np.einsum(
    'sn,nij->sij',
    sMat,
    counts
    ) # this determines the score given any possible center cell. quicker than doing a single time due to vectorization
    finalScores = np.take_along_axis(
    allScores,
    fbcaCur[np.newaxis, :, :],
    axis=0
    )[0]
    return finalScores

def makeScatter(filename,title = " "): # we assume X: Y
    with open(filename) as f:
        text = f.read()

    matches = re.findall(r"(-?\d+)\s*:\s*(-?\d+)", text) # gets any possible integers

    x = [int(a) for a, _ in matches]
    y = [int(b) for _, b in matches]

    plt.scatter(x, y, s=10)
    plt.ylim(0, max(y)+5)
    plt.title(title)
    plt.xlabel("Number of Generations")
    plt.ylabel("Number Weakly Behaviourally Equivlance Classes")
    plt.savefig(f"{filename}.png", dpi=300)
    plt.close()
    return x, y

def max_moore_neighbor_indices(arr,S,neighbourhood=NEIGHBOURHOOD):
    
    # Toroidal padding
    padded = np.pad(arr, 1, mode='wrap')

    # Shape: (m, n, 3, 3)
    windows = sliding_window_view(padded, neighbourhood.shape)

    # Flatten neighborhood
    flat = windows.reshape(*arr.shape, neighbourhood.size).copy()


    # Index (0..8) of largest neighbor
    argmax = np.argmax(flat, axis=-1)

    # Convert neighborhood index -> row/col offset
    di = argmax // neighbourhood.shape[1] - neighbourhood.shape[0] // 2 # THIS IS NOW CORRECT
    dj = argmax % neighbourhood.shape[1] - neighbourhood.shape[0] // 2 # THIS IS NOW CORRECT

    # Global coordinates
    rows, cols = np.indices(arr.shape)
    max_rows = (rows + di) % arr.shape[0]
    max_cols = (cols + dj) % arr.shape[1]

    return max_rows, max_cols

def updateFBCA(fbcaCur, S, sMat, neighbourhood = NEIGHBOURHOOD):
    scores = getFinalScores(fbcaCur, S, sMat, neighbourhood) # gets the scores
    next_rows, next_cols = max_moore_neighbor_indices(scores,S,neighbourhood) # finds the best indicies
    fbcaNext = fbcaCur[next_rows, next_cols] #updates the map
    return fbcaNext

def runFBCA(S, sMat, h= H, w = W, neighbourhood = NEIGHBOURHOOD, steps=GENS, show = False, showFinal = False, filename = "output.png", colours = COLOURS, fixedRNG = False):
    fbcaCur = initFBCA(np.zeros((h, w), dtype=np.uint8) , S, fixedRNG = fixedRNG) 
    frames = []
    for step in range(steps):
        if show:
            frames.append(render(fbcaCur, colours, filename = f"{filename}{step}.png", save=False))
        fbcaCur = updateFBCA(fbcaCur, S, sMat, neighbourhood)
    if showFinal:
        render(fbcaCur, colours, filename = f"{filename}.png")
    if show:
        frames[0].save(f"{filename}.gif", save_all=True, append_images=frames[1:])
    # incase we want to make a dedicated file for each output in text
    # with open(f"{filename}.txt", "w") as f:
    #     np.savetxt(f"{filename}.txt", fbcaCur, fmt='%d') 

    return fbcaCur

def sanityCheck(h = H ,w= W,s = S):
    fbcaCur = np.eye(h, dtype=np.uint8) # current state grids

    # fbcaCur = initFBCA(fbcaCur, s)

    render(fbcaCur, COLOURS, "eye.png")
    print("Should be an orange line on black background called eye.png")

def sanityCheck2(s, sMat = SMAT, neighbourhood = NEIGHBOURHOOD):
    s = 3
    board = np.array([
        [1,1,1,1],
        [1,0,2,2],
        [1,2,2,2],
        [1,2,1,2]
    ])
    print("Given FBCA with states")
    print(board)
    print("And score matrix")
    print(sMat)
    scores = getFinalScores(board, s, sMat, neighbourhood)
    print("We score as follows")
    print(scores)
    next_rows, next_cols = max_moore_neighbor_indices(scores,S)
    print("Finding the max nearby value as [row, col]")
    test = scores[next_rows, next_cols]
    print(test)
    print("The corresponding state in the board is:")
    test = board[next_rows, next_cols]
    print(test)

def readScoreMatricies(fileName):
    with open(fileName) as f:
        text = f.read()
    totalBehaviours = int(re.search(r'Total behaviours detected:\s*(\d+)', text).group(1)) #group 1 implies we are taking (d) by itself
    matrixAsString = re.findall(r'\[\[(.*?)\]\]', text, re.DOTALL) 

    allScoreMatricies = []
    for mat in matrixAsString:
        rows = mat.strip().split('\n') # kills the newlines
        matrix = []
        for row in rows:
            nums = re.findall(r"-?\d+(?:\.\d+)?(?:[eE][+-]?\d+)?", row) #parses the numbers
            # the e stuff from above clears out some very small numbers
            matrix.append([float(x) for x in nums]) #puts them numerically back in
        allScoreMatricies.append(matrix) #adds it in

    matrices = [np.array(m) for m in allScoreMatricies] #turns them into numpy matricies
    return(matrices)

# GENERAL SCORE MATRIX OF FORM
# EW = sqrt(R^2 - X^2 - Y^2)
# [X + Y + EW, Y- X- EW]  
# [EW - X - Y, X- Y- EW]  
# SEE MASTERS THESIS FOR JUSTIFICATIONS 

# for sanity:
# we pick an R for arbtirary projection radius size
# we then constrain an x on the range of -R to R
# we then compute y as -sqrt(R^2 - X^2) to sqrt(R^2 - X^2) 

def detectBehaviours(startX, radiusOfProjection, granularity, states, gens, fileName = "defaultOutput.txt",showEachBehaviour = True, getGifs = False, getFinals = False):
    detectedBehaviours = []
    record = open(fileName, "w")
    for x in np.arange(-startX, startX + granularity, granularity): # all xs
        print(f"Non-linearly {(x+startX)/(2*startX)*100:.1f}% complete")
        print(f"Found: {len(detectedBehaviours)} behaviours so far")
        rSquared = radiusOfProjection**2
        xSquared = x**2
        isYPossible = rSquared - xSquared >= 1e-11
        if x == -startX:
            y = 0
            isYPossible = True
        if isYPossible:
            yMax = np.sqrt(rSquared - xSquared)
            yMin = -yMax
            for y in np.arange(yMin, yMax + granularity, granularity): # all ys (this code is slow)
                ew = np.sqrt(rSquared - xSquared - y**2) 
                ewPossible = not np.isnan(ew)
                if ewPossible:
                    scoreMatrix = np.array([
                        [x + y + ew, y - x - ew],
                        [ew - x - y, x - y - ew]
                    ],dtype=np.float32)
                    finalFBCA = runFBCA(states, scoreMatrix, steps=gens, show=False, showFinal=False,fixedRNG = True)
                    isIn = False
                    for behaviour in detectedBehaviours:
                        if (finalFBCA == behaviour[1]).all():
                            isIn = True
                            break
                    if not isIn:
                        detectedBehaviours.append((scoreMatrix, finalFBCA))
    print(f"From {-startX} to {startX} and {yMin} to {yMax} with granularity {granularity}, we found {len(detectedBehaviours)} behaviours")
    record.write(f"Total behaviours detected: {len(detectedBehaviours)}\n")
    idx = 0
    for behaviour in detectedBehaviours:
        idx += 1
        record.write(f"Behaviour {idx}\n")
        record.write(f"Represented by Score Matrix:\n{behaviour[0]}\n\n")
        if showEachBehaviour:
            render(behaviour[1], COLOURS, filename = f"{fileName}behaviour{idx}.png")
        if getGifs or getFinals:
            runFBCA(states, behaviour[0], steps=gens, show=getGifs, showFinal=getFinals,fixedRNG = True,filename=str(idx))
    record.close()
    return detectedBehaviours

