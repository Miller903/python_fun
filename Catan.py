import numpy as np
import networkx as nx
import matplotlib.pyplot as plt
import scipy.optimize as opt
import torch
from torch import nn
import torch.optim as optim
if torch.cuda.is_available():
    device = torch.device("cuda")
elif torch.backends.mps.is_available():
    device = torch.device("mps")
else:
    device = torch.device("cpu")
print(f"Using device: {device}")
torch.autograd.set_detect_anomaly(True)

class tile:
    def __init__(self, resource, number):
        self.resource = resource
        self.number = number
        self.robber = False
        self.adjacentSettlements = []

    def place_robber(self):
        self.robber = True

    def remove_robber(self):
        self.robber = False

class settlement():
    def __init__(self, num):
        self.isOccupied = False
        self.player = None
        self.isCity = False
        self.number = num
    def __str__(self):
        if self.player is None:
            return str(self.number)
        else:
            string = str(self.number) + ' ' + str(self.player.color) + ' ' + str(self.isCity)
            return string

class road:
    def __init__(self, adjacentSettlements):
        self.isOccupied = False
        self.player = None
        self.settlements = adjacentSettlements

class player:
    def __init__(self, isBot = True):
        self.settlements = []
        self.roads = []
        self.hand = []
        self.color = 'blue'
        self.isBot = isBot

def move_robber(oldTile, newTile):
    oldTile.remove_robber()
    newTile.place_robber()
    return

def steal (player1, player2):
    if player2.hand == []:
        return
    else:
        card = np.random.choice(player2.hand)
        player2.hand.remove(card)
        player1.hand.append(card)
        return

def discardHalf(playerX):
    n = len(playerX.hand) // 2
    for i in range (0,n):
        if playerX.isBot:
            playerX.hand.pop(0)
        else:
            print(playerX.hand)
            print("Select " + n + "resouces to discard")
            playerX.hand.remove(input())

def roll(rollingPlayer):
    number = np.random.randint(1,7) + np.random.randint(1,7)
    if number == 7:
        for playerX in players:
            if len(playerX.hand) > 7:
                discardHalf(playerX)
        #Insert stealing later
        #steal(rollingPlayer)
        #Insert moving the robber later
        return
    for i in range(len(tiles)):
        if tiles[i].number == number and not tiles[i].robber:
            for sett in tiles[i].adjacentSettlements:
                if sett.player is not None:
                    player = sett.player
                    resource = tiles[i].resource
                    player.hand.append(resource)
                    if sett.isCity:
                        player.hand.append(resource)

def makeMap():
    global settlements
    settlements = []
    for i in range (0,54):
        settlements.append(settlement(i))

    global roads
    roads = []
    for i in range(0,53):
        roads.append(road([settlements[i], settlements[i+1]]))
    for i in range(0,5):
        roads.append(road([settlements[2+5*i], settlements[31+3*i]]))
        roads.append(road([settlements[4+5*i], settlements[33+3*i]]))
    for i in range(0,5):
        roads.append(road([settlements[32+3*i], settlements[49+i]]))
    roads.append(road([settlements[27], settlements[46]]))
    roads.append(road([settlements[48], settlements[53]]))
    roads.append(road([settlements[47], settlements[30]]))
    roads.append(road([settlements[0], settlements[29]]))

    numbers = [2,3,3,4,4,5,5,6,6,8,8,9,9,10,10,11,11,12]
    resources = ['wood', 'wood', 'wood', 'wood', 'brick', 'brick', 'brick', 'sheep', 'sheep', 'sheep', 'sheep', 'wheat', 'wheat', 'wheat', 'wheat', 'ore', 'ore', 'ore']
    np.random.shuffle(numbers)
    np.random.shuffle(resources)
    global tiles
    tiles = []
    for i in range(0,18):
        tiles.append(tile(resources[i], numbers[i]))
    tiles.append(tile('desert',0))
    np.random.shuffle(tiles)
    for i in range(0,5):
        tiles[2*i + 1].adjacentSettlements = [settlements[2+5*i],settlements[3+5*i],settlements[4+5*i],settlements[31+3*i],settlements[32+3*i],settlements[33+3*i]]
        tiles[2*i + 2].adjacentSettlements = [settlements[4+5*i],settlements[5+5*i],settlements[6+5*i],settlements[7+5*i],settlements[33+3*i],settlements[34+3*i]]
    tiles[0].adjacentSettlements = [settlements[0],settlements[1],settlements[2],settlements[29],settlements[30],settlements[31]]
    tiles[11].adjacentSettlements = [settlements[27],settlements[28],settlements[29],settlements[30],settlements[46],settlements[47]]
    tiles[18].adjacentSettlements = [settlements[48],settlements[49],settlements[50],settlements[51],settlements[52],settlements[53]]
    for i in range(0,4):
        tiles[13+i].adjacentSettlements = [settlements[32+3*i],settlements[33+3*i],settlements[34+3*i],settlements[35+3*i],settlements[49+i],settlements[50+i]]
    tiles[12].adjacentSettlements = [settlements[30],settlements[31],settlements[32],settlements[47],settlements[48],settlements[49]]
    tiles[17].adjacentSettlements = [settlements[44],settlements[45],settlements[46],settlements[47],settlements[48],settlements[53]]

    edges = []
    for i in range(len(roads)):
        edges.append([roads[i].settlements[0],roads[i].settlements[1]])
    global G
    G = nx.Graph()
    G.add_nodes_from(settlements)
    G.add_edges_from(edges)
    global pos
    pos = nx.kamada_kawai_layout(G)
    global board
    board = vectorizeBoardState(players[0])
    return tiles, settlements, roads, G, pos, board

def vectorizeBoardState(playerX):
    vec = []
    resources = ['desert', 'wood', 'brick', 'wheat', 'sheep', 'ore']
    for tile in tiles:
        vec.append(tile.number)
        vec.append(resources.index(tile.resource))
    vec.append(players.index(playerX) + 1)
    for sett in settlements:
        if sett.player is None:
            vec.append(0)
        else:
            vec.append(players.index(sett.player) + 1)
        vec.append(int(sett.isCity))
    for road in roads:
        if road.player is None:
            vec.append(0)
        else:
            vec.append(players.index(road.player))
    for resource in resources[1:6]:
        vec.append(playerX.hand.count(resource))
    vec = torch.tensor(vec).float()
    return vec
    #note: this should be a length 224 vector. Or I suppose, 224 tensor



def showMap():
    plt.figure()
    nx.draw(G, pos, with_labels = True)
    for tile in tiles:
        x_cent = [pos[sett][0] for sett in tile.adjacentSettlements]
        y_cent = [pos[sett][1] for sett in tile.adjacentSettlements]
        x_cent = sum(x_cent)/6
        y_cent = sum(y_cent)/6
        plt.text(x_cent, y_cent, tile.resource)
        plt.text(x_cent, y_cent - 0.1, tile.number)
    for player in players:
        for settlement in player.settlements:
            plt.scatter(pos[settlement][0],pos[settlement][1], color = player.color, s=1000)
        for road in player.roads:
            p1 = pos[road.settlements[0]]
            p2 = pos[road.settlements[1]]
            plt.plot([p1[0], p2[0]],[p1[1],p2[1]], color= player.color,linewidth = 3)
    plt.show(block = False)
    plt.pause(2)
    return

def placeStartingSettlement(playerX):
    output = forward(playerX)
    settOutput = output[5:59]
    if playerX.isBot:
        validChoices = []
        for sett in settlements:
            if sett.player is None:
                validChoices.append(sett)
        if validChoices == []:
            return False
        sett = chooseFromValidChoices(playerX, settlements, validChoices, settOutput, 'settlement')
        sett.player = playerX
        playerX.settlements.append(sett)
        return True
    print(playerX.color + " place a settlement. Write the settlement number")
    showMap()
    location = int(input())
    sett = settlements[location]
    if sett.player is None:
        sett.player = playerX
        playerX.settlements.append(sett)
        return True
    return False

def placeSettlement(playerX, output):
    if playerX.isBot:
        validChoices = []
        for road in playerX.roads:
            for sett in road.settlements:
                if sett.player is None:
                    validChoices.append(sett)
        if validChoices == []:
            return False
        sett = chooseFromValidChoices(playerX, settlements, validChoices, output, 'settlement')
        sett.player = playerX
        playerX.settlements.append(sett)
        return True
    print(playerX.color + " place a settlement. Write the settlement number")
    showMap()
    location = int(input())
    sett = settlements[location]
    isAdjacent = False
    for road in playerX.roads:
        if road.settlements[0] == sett or road.settlements[1] == sett:
            isAdjacent = True
    if sett.player is None and isAdjacent:
        sett.player = playerX
        playerX.settlements.append(sett)
        return True
    return False

def placeCity(playerX, output):
    if playerX.isBot:
        validChoices = []
        for sett in playerX.settlements:
            if sett.isCity == False:
                validChoices.append(sett)
        if validChoices == []:
            return False
        city = chooseFromValidChoices(playerX, settlements, validChoices, output, 'settlement')
        city.isCity = True
        return True
    print(playerX.color + " place a settlement. Write the settlement number")
    showMap()
    location = int(input())
    if settlements[location].player == playerX:
        settlements[location].isCity = True
        return True
    return False

def placeRoad(playerX, output):
    if playerX.isBot:
        validChoices = []
        for baseRoad in playerX.roads:
            for newRoad in roads:
                if newRoad.player is None and not set(baseRoad.settlements).isdisjoint(newRoad.settlements):
                    validChoices.append(newRoad)
        if validChoices == []:
            return False
        roadChoice = chooseFromValidChoices(playerX, roads, validChoices, output, 'road')
        roadChoice.player = playerX
        playerX.roads.append(roadChoice)
        return True
    print(playerX.color + " place a road. Write the numbers of the two adjacent settlement locations")
    showMap()
    location1 = int(input())
    location2 = int(input())
    for road in roads:
        if road.settlements == [settlements[location1], settlements[location2]] or road.settlements == [settlements[location2], settlements[location1]]: 
            isAdjacent = False
            for rd in playerX.roads:
                if road.settlements[0] == rd.settlements[0] or road.settlements[1] == rd.settlements[0] or road.settlements[0] == rd.settlements[1] or road.settlements[1] == rd.settlements[1]:
                    isAdjacent = True
            if rd.player is None and isAdjacent:                
                road.player = playerX
                playerX.roads.append(road)
                print("road placed")
                return True
    return False

def placeStartingRoad(playerX):
    output = forward(playerX)
    roadOutput = output[59:131]
    if playerX.isBot:
        validChoices = []
        for road in roads:
            for sett in road.settlements:
                if sett in playerX.settlements:
                    validChoices.append(road)
        if validChoices == []:
            return False
        road = chooseFromValidChoices(playerX, roads, validChoices, roadOutput, 'road')
        road.player = playerX
        playerX.roads.append(road)
        return True
    print(playerX.color + " place a road. Write the adjacent road numbers")
    showMap()
    location = int(input())
    sett = settlements[location]
    if sett.player is None:
        sett.player = playerX
        playerX.settlements.append(sett)
        return True
    else:
        return False

def buildSettlement(playerX, output):
    if 'wheat' in playerX.hand and 'sheep' in playerX.hand and 'wood' in playerX.hand and 'brick' in playerX.hand:
        playerX.hand.remove('wheat')
        playerX.hand.remove('sheep')
        playerX.hand.remove('wood')
        playerX.hand.remove('brick')
        success = placeSettlement(playerX, output)
    else:
        return False
    return success

def buildRoad(playerX, output):
    if 'wood' not in playerX.hand or 'brick' not in playerX.hand:
        return False
    playerX.hand.remove('wood')
    playerX.hand.remove('brick')
    success = placeRoad(playerX, output)
    return success

def trade(playerX, giveOutput, getOutput):
    if playerX.isBot:
        resources = ['wood', 'brick', 'wheat', 'sheep', 'ore']
        validGiveChoices = []
        for resource in resources:
            if playerX.hand.count(resource) > 3:
                validGiveChoices.append(resource)
        if validGiveChoices == []:
            return False
        
        give = chooseFromValidChoices(playerX, resources, validGiveChoices, giveOutput, 'give')
        get = chooseFromValidChoices(playerX, resources, resources, getOutput, 'get')
    else:
        print("Which resource would you like to give? [wood], [brick], [ore], [wheat], [sheep]")
        give = input()
        print("Which resource would you like to get? [wood], [brick], [ore], [wheat], [sheep]")
        get = input()
        if playerX.hand.count(give) <4:
            return False
    playerX.hand.remove(give)
    playerX.hand.remove(give)
    playerX.hand.remove(give)
    playerX.hand.remove(give)
    playerX.hand.append(get)
    return True


def buildCity(playerX, output):
    if playerX.hand.count('wheat') < 2 or playerX.hand.count('ore') < 3:
        return False
    playerX.hand.remove('wheat')
    playerX.hand.remove('wheat')
    playerX.hand.remove('ore')
    playerX.hand.remove('ore')
    playerX.hand.remove('ore')
    success = placeCity(playerX, output)
    return success

def takeTurn(playerX):
    if playerX.isBot:
        #already softmaxed to form a probability distribution
        output = forward(playerX)
        
        chosenAction = chooseFromValidChoices(playerX, ['settle', 'city', 'road', 'trade', 'end turn'], ['settle', 'city', 'road', 'trade', 'end turn'], output[0:5], 'action')
        if chosenAction == 'settle':
            worked = buildSettlement(playerX, output[5:59])
            if not worked:
                return worked
        elif chosenAction == 'city':
            worked = buildCity(playerX, output[5:59])
            if not worked:
                return worked
        elif chosenAction == 'road':
            worked = buildRoad(playerX, output[59:131])
            if not worked:
                return worked
        elif chosenAction == 'trade':
            worked = trade(playerX, output[131:136], output[136:141])
            if not worked:
                return worked
        else:
            return True
        takeTurn(playerX)
        return
    print("Choose from the following options: settle [s], city [c], road [r], trade [t], end turn [e]")
    option = input()
    if option == 's':
        buildSettlement(playerX)
    elif option == 'c':
        buildCity(playerX)
    elif option =='r':
        buildRoad(playerX)
    elif option =='t':
        trade(playerX)
    else:
        return
    takeTurn(playerX)
    return

players = []
def setup(newMap = True):
    Player1 = player()
    Player2 = player()
    Player3 = player()
    Player4 = player()
    Player2.color = 'green'
    Player3.color = 'orange'
    Player4.color = 'red'
    global players
    players = [Player1, Player2, Player3, Player4]
    if newMap:
        makeMap()
    for playerX in players:
        placeStartingSettlement(playerX)
        placeStartingRoad(playerX)
    for playerX in reversed(players):
        placeStartingSettlement(playerX)
        placeStartingRoad(playerX)
    return

def play():
    setup()
    maxPts = 2
    lenGame = 0
    winningPlayer = players[0]
    while maxPts < 10:
        playerX = players[lenGame % 4]
        roll(playerX)
        takeTurn(playerX)
        pts = [len(P.settlements) for P in players]
        maxPts = max(pts)
        winningPlayer = players[pts.index(maxPts)]
        lenGame += 1
        print(lenGame, maxPts)
        if lenGame % 5000 == 0:
            showMap()
    showMap()
    print("Game length: " + str(lenGame))
    return winningPlayer, lenGame

def chooseFromValidChoices(playerX, allChoices, validChoices, output, choiceType = ''):
    indices = [allChoices.index(x) for x in validChoices]
    validOutputs = np.array([])
    for x in indices:
        validOutputs = np.append(validOutputs, float(output[x]))
    validOutputs = validOutputs / np.sum(validOutputs)
    rand = np.random.rand()
    for i in range(len(validOutputs)):
        if np.sum(validOutputs[0:i+1]) > rand:
            choicesMade.append([playerX, allChoices.index(validChoices[i]), output, choiceType])
            return validChoices[i]
    print("Error here, didn't chose anything")
    return validChoices[len(validChoices) - 1]


def train(optimizer, episodes=1000):
    #pretraining so that the bot isn't totally garbage and the games go faster:
    lossFn = nn.MSELoss()
    for episode in range(100000):
        global choicesMade
        choicesMade = []
        optimizer.zero_grad()
        setup()
        naiveScores = []
        for playerX in players:
            resources = set([])
            playerScore = 0
            for sett in playerX.settlements:
                for tile in tiles:
                    if sett in tile.adjacentSettlements:
                        playerScore = playerScore + 7 - np.abs(7 - tile.number)
                        if not tile.resource == 'desert':
                            resources.add(tile.resource)
            #150 is the max possible score for this. Typical good score would be around 110. So .733 after dividing
            playerScore = playerScore * len(resources) / 150.0
            naiveScores.append(playerScore)
        print(naiveScores)
        maxScore = max(naiveScores)
        bestPlayer = players[naiveScores.index(maxScore)]
        winningChoices = torch.tensor([])
        winningChoices = winningChoices.to(device)
        winningChoices.requires_grad = True
        realChoices = torch.tensor([])
        realChoices.requires_grad = True
        realChoices = realChoices.to(device)
        for choice in choicesMade:
            if choice[0] == bestPlayer:
                goodChoice = [0.0]*len(choice[2])
                goodChoice[choice[1]] = 1.0
                goodChoice = torch.tensor(goodChoice, requires_grad=True)
                goodChoice = goodChoice.to(device)
                winningChoices = torch.cat((winningChoices, goodChoice))
                realChoices = torch.cat((realChoices , choice[2]))
        totalLoss = lossFn(realChoices, winningChoices)
        totalLoss = totalLoss * np.square(maxScore) * 1.5
        totalLoss.backward()
        optimizer.step()
        print(maxScore)
        if episode % 1000 == 0:
            print("pretraining episode: ", episode)
            showMap()

    for episode in range(episodes):
        optimizer.zero_grad()
        choicesMade = []
        winner, gameLength = play()
        print("num choices made: ", len(choicesMade))
        lossFn = nn.MSELoss()
        totalLoss = torch.tensor([])
        totalLoss.to(device)
        winningChoices = torch.tensor([])
        winningChoices = winningChoices.to(device)
        winningChoices.requires_grad = True
        realChoices = torch.tensor([])
        realChoices.requires_grad = True
        realChoices = realChoices.to(device)
        for choice in choicesMade:
            if choice[0] == winner:
                goodChoice = [0.0]*len(choice[2])
                goodChoice[choice[1]] = 1.0
                goodChoice = torch.tensor(goodChoice, requires_grad=True)
                goodChoice = goodChoice.to(device)
                winningChoices = torch.cat((winningChoices, goodChoice))
                realChoices = torch.cat((realChoices , choice[2]))
        totalLoss = lossFn(realChoices, winningChoices)
        totalLoss.backward()
        optimizer.step()
        print(f"Episode {episode}")

model = nn.Sequential(
    #Input board state is 224 vector
    nn.Linear(224, 224),
    nn.ReLU(),
    nn.Linear(224, 128),
    nn.ReLU(),
    nn.Linear(128, 128),
    nn.ReLU(),
    #Output decision heatmap. The first 5 are what to do, the next 54 the settlement location, the next 72 the road location, the next 10 the card to trade
    nn.Linear(128, 141)
)
model.to(device)

def forward(playerX):
    currentBoard = vectorizeBoardState(playerX)
    currentBoard = currentBoard.to(device)
    currentBoard = torch.flatten(currentBoard)
    logits = model.forward(currentBoard)
    probs = torch.softmax(logits, dim = -1)
    return probs


choicesMade = []
optimizer = optim.Adam(model.parameters(), lr=1e-3)
train(optimizer)
play()