from enum import Enum
import rhinoscriptsyntax as rs
import Rhino
import scriptcontext as sc
import math
import random
import System.Drawing

#=================================================
#=================================================
#=================================================

XB, YB, ZB = 16, 16, 32
BZero = 0 #Zero
Xdiv, Ydiv, Zdiv = 1, 1, 1
XU = int(XB / Xdiv) #How many units in that direction
YU = int(YB / Ydiv) #How many units in that direction
ZU = int(ZB / Zdiv) #How many units in that direction
Density = 80 # A number between 0 and 100 (%)
AptSize = 6 # Unit Amount in Apts
#BranchMath = (((Xdiv * Ydiv * Zdiv) / (100 / Density)) / AptSize)
#Branches = int(BranchMath)
Branches = 20
Rules = AptSize
color = System.Drawing.Color.FromArgb(200,200,200)


print("Branches: ", Branches, " Rules: ", Rules)
#====Clear Everything====
# Get the list of layers
layer_table = sc.doc.Layers
layerlist = [layer for layer in layer_table if not layer.IsDeleted]

# Iterate through the layers
for layer in layerlist:
    if layer_table.CurrentLayerIndex == layer.Index:
        continue
        #print("current layer is:")
        #print(layer.Name)
    else:
        # Purge the layer
        layer_table.Purge(layer.Index, True)


#=================================================
#------------------------  CellState ----------------------------#
class CellState(Enum):
    EMPTY = 0
    APARTMENT = 1
    SHARED = 2
    GROWTH = 3
    #GROWTH1 = 3
    #GROWTH2 = 4

    
    # add more types to this list. cells will be drawn on layers with these names


#------------------------  Cell ----------------------------#
class Cell:
    # make a cell at a (x,y,z) location with an initial Cell State
    def __init__(self, coordinates, initialState=CellState.EMPTY):
        if not isinstance(coordinates, tuple) or len(coordinates) != 3:
            raise ValueError("Coordinates must be a tuple of 3 integers")
        self.x, self.y, self.z = coordinates
        self.state = initialState
        self.rhinoID = None

    
    #simple check if empty
    def isEmpty(self):
        return self.state == CellState.EMPTY
    #simple function to set cell to EMPTY

    def isShared(self):
        return self.state == CellState.SHARED
    
    def reset(self):
        self.state = CellState.EMPTY

    #allows us to use myCell[0] to get myCell.x, etc.
    def __getitem__(self, index):
        if index == 0:
            return self.x
        elif index == 1:
            return self.y
        elif index == 2:
            return self.z
        else:
            raise IndexError("Cell index out of bounds")

    #allows us to use myCell[0] to set myCell.x, etc.
    def __setitem__(self, index, value):
        if index == 0:
            self.x = value
        elif index == 1:
            self.y = value
        elif index == 2:
            self.z = value
        else:
            raise IndexError("Cell index out of bounds")

    # convert a Cell to a tuple (x,y,z)
    def to_tuple(self):
        return (self.x, self.y, self.z)

    # check if cell1 == cell2 - ONLY the (x,y,z) values (not the state, etc.)
    def __eq__(self, other):
        if not isinstance(other, Cell):
            return NotImplemented
        return self.x == other.x and self.y == other.y and self.z == other.z

    @classmethod
    #def cycle(cls, dirs, dir):
    def cycle(cls, dirs, dir):
        # first make sure dirs is x,y, z E [-1,0,1]
        for i in range(0,3):
            if dirs[i] < 0: dirs[i] = -1
            if dirs[i] > 0: dirs[i] = 1

        if not isinstance(dir, Cell):
            raise ValueError("Input must be a Cell instance")
        if abs(dir[0]) == 1:
            return cls((0, dirs[1], 0))
        elif abs(dir[1]) == 1:
            return cls((0, 0, dirs[2]))
        elif abs(dir[2]) == 1:
            return cls((dirs[0], 0, 0))
        else:
            raise ValueError("Invalid cell coordinates for cycling")


    #draws an appropriate box in Rhino, sets to correct layer, saves the ID
    def draw(self, b):
        if self.state == CellState.EMPTY:
            return
        if self.rhinoID:
            rs.DeleteObject(self.rhinoID)
            self.rhinoID = None

        center = (self.x, self.y, self.z)
        intvl = Rhino.Geometry.Interval(-0.499999, 0.499999)
        parent_layer_name = self.state.name
        sub_layer_name = f"{parent_layer_name}::{b}"


        if self.state == CellState.APARTMENT: #Apartment Color
            cf = random.randint(0,4)
            if cf == 0: color = System.Drawing.Color.FromArgb(99, 231, 255) #Blue1
            elif cf == 1: color = System.Drawing.Color.FromArgb(79, 184, 204) #Blue2
            elif cf == 2: color = System.Drawing.Color.FromArgb(59, 138, 153) #Blue3
            elif cf == 3: color = System.Drawing.Color.FromArgb(44, 101, 115) #Blue4
            else: color = System.Drawing.Color.FromArgb(29, 67, 77) #Blue5

        elif self.state == CellState.SHARED: #Shared Color
            if b <= 5: color = System.Drawing.Color.FromArgb(127, 255, 127) #Green1
            elif 5 < b <= 8: color = System.Drawing.Color.FromArgb(101, 204, 101) #Green2
            elif 8 < b <= 12: color = System.Drawing.Color.FromArgb(76, 153, 76) #Green3
            elif 12 < b <= 18: color = System.Drawing.Color.FromArgb(64, 127, 64) #Green4
            else: color = System.Drawing.Color.FromArgb(51, 102, 51) #Green5
        

        # Check if the parent layer exists, if not, create it
        parent_layer_index = sc.doc.Layers.Find(parent_layer_name, True)
        if parent_layer_index < 0:
            parent_layer_index = sc.doc.Layers.Add(parent_layer_name, color)
            parent_layer_index = sc.doc.Layers.Find(parent_layer_name, True)

        # Check if the sublayer exists, if not, create it
        sub_layer_index = sc.doc.Layers.Find(sub_layer_name, True)
        if sub_layer_index < 0:
            parent_layer = sc.doc.Layers[parent_layer_index]
            sub_layer = Rhino.DocObjects.Layer()
            sub_layer.Name = sub_layer_name
            sub_layer.Color = color
            sub_layer.ParentLayerId = parent_layer.Id

            # Create a material and set its properties
            material = Rhino.DocObjects.Material()
            material.DiffuseColor = color
            if self.state == CellState.APARTMENT:
                material.Transparency = 0.88  # Set transparency (0.0 = opaque, 1.0 = fully transparent)
            elif self.state == CellState.SHARED:
                material.Transparency = 0.94  # Set transparency (0.0 = opaque, 1.0 = fully transparent)

            material_index = sc.doc.Materials.Add(material)
            material_id = sc.doc.Materials[material_index].Id

            sub_layer.RenderMaterialIndex = material_index  # Assign the material index to the sublayer
            sc.doc.Layers.Add(sub_layer)
 
            
        boxGeo = Rhino.Geometry.Box(Rhino.Geometry.Plane(Rhino.Geometry.Point3d(self.x, self.y, self.z), Rhino.Geometry.Vector3d.ZAxis), intvl, intvl, intvl)
         
        # Add the box to the document on the specified layer
        obj_id = sc.doc.Objects.AddBox(boxGeo)
        if obj_id:
            layer = sc.doc.Layers.Find(sub_layer_name, True)
            obj = sc.doc.Objects.Find(obj_id) #Finds id, this is a command I could have used a long time ago
            obj.Attributes.LayerIndex = layer
            obj.CommitChanges()
        
        self.rhinoID = obj_id



   #these are CLASS methods which can be called like Cell.goEast() and returns a cell (1,0,0), etc.
    @classmethod
    def goNorth(cls):
        return (0, 1, 0)
        #return cls((0, 1, 0))
    @classmethod
    def goSouth(cls):
        return (0, -1, 0)
    @classmethod
    def goEast(cls):
        return (1, 0, 0)
    @classmethod
    def goWest(cls):
        return (-1, 0, 0)
    @classmethod
    def goUp(cls):
        return (0, 0, 1)
    @classmethod
    def goDown(cls):
        return (0, 0, -1)
    @classmethod # This is where the gap directions start -----
    def gapNorth(cls):
        return (0, 2, 0)
    @classmethod
    def gapSouth(cls):
        return (0, -2, 0)
    @classmethod
    def gapEast(cls):
        return (2, 0, 0)
    @classmethod
    def gapWest(cls):
        return (-2, 0, 0)


#----------------- Construct Apartments ---------------------
class ConstructApts:
    def __init__(self, XBdim, YBdim, ZBdim):
        self.XBdim = XBdim
        self.YBdim = YBdim
        self.ZBdim = ZBdim
        self.cells = {}
        self.matrix = [[[Cell((i, j, k)) for k in range(ZBdim)] for j in range(YBdim)] for i in range(XBdim)]
        self.StartList = []
        self.failed_coords = set()
        
        

    def isValidCell(self, coordinates):
        x, y, z = coordinates
        return 0 <= x < self.XBdim and 0 <= y < self.YBdim and 0 <= z < self.ZBdim

    def Shared(self):
        self.state = CellState.SHARED

    def __getitem__(self, coordinates):
        return self.cells.get(coordinates)

    def __setitem__(self, coordinates, cell):
        self.cells[coordinates] = cell

    def checkdir(self, cell_coords, dir):
        next_cell_coords = (cell_coords[0] + dir[0], cell_coords[1] + dir[1], cell_coords[2] + dir[2])

        if self.isValidCell(next_cell_coords):
            next_cell = self[next_cell_coords] or Cell(next_cell_coords, CellState.EMPTY)
            self[next_cell_coords] = next_cell
            if next_cell.isEmpty():
                return True
        return False


    def check_start_cell(self, cell_coords):
        if cell_coords in self.StartList:
            return True
        else: 
            self.StartList.append(cell_coords)
            return False
    
    #----Main Math For Making Apartments
    def construct_apartments(self):
        b = 0
        branchIters = 0
        while b <= Branches and branchIters < 50:
            cell_coords = (random.randint(0, self.XBdim - 1), random.randint(0, self.YBdim - 1), random.randint(0, self.ZBdim - 1))
            if self.check_start_cell(cell_coords) == True:
                print("repeated starting cell")
                branchIters += 1
            else:
                b += 1
                new_cell = self.matrix[cell_coords[0]][cell_coords[1]][cell_coords[2]]
                new_cell.state = CellState.APARTMENT
                self[cell_coords] = new_cell
                new_cell.draw(b)

                direction = [random.randint(-1, 1), random.randint(-1, 1), random.randint(-1, 1)]
                max_iters = 100
                
                count = 0
                r = 0
                
                while r < Rules and count < max_iters:
                    count += 1

                    #ADJUST WEIGHTS HERE +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
                    choices = [Cell.goNorth(), Cell.goEast(), Cell.goWest(), Cell.goSouth(), Cell.goUp(), Cell.goDown(), Cell.gapNorth(), Cell.gapEast(), Cell.gapWest(), Cell.gapSouth()]
                    weights = [50, 50, 5, 5, 50, 5, 20, 20, 20, 20] 
                    #ADJUST WEIGHTS HERE +++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++++
                    while True:
                        dir = random.choices(choices, weights, k=1)[0]  # Ensure dir is a single direction, not a list
                        next_cell_coords = (cell_coords[0] + dir[0], cell_coords[1] + dir[1], cell_coords[2] + dir[2])
                        if self.checkdir(next_cell_coords, dir):
                            break  # Exit the loop if the direction is valid

                    if self.isValidCell(next_cell_coords):
                        next_cell = self.matrix[next_cell_coords[0]][next_cell_coords[1]][next_cell_coords[2]]
                        if next_cell.isEmpty():
                            next_cell.state = CellState.APARTMENT
                            next_cell.draw(b)
                            cell_coords = next_cell_coords
                            r += 1
                        else:
                            self.failed_coords.add(next_cell_coords)
                            print("FAILED")

    #-- Getting amount of surrounding cells
    def get_surrounding_apartment_cells(self, current_cell, cells, distance_threshold=8):
        apartment_cells = []
        surrounding = 0
    
        for cell in cells:
            if cell.state == CellState.APARTMENT:
                distance = math.sqrt((cell.x - current_cell.x)**2 + (cell.y - current_cell.y)**2 + (cell.z - current_cell.z)**2)
                if distance < distance_threshold:
                    apartment_cells.append(cell)
                    surrounding += 1
        
        #THIS IS THE SECTION WHERE I DRAW VISUAL ACCESS POINTS
        if surrounding >= 3:

            Visual_Access = "Visual_Access"
            col = System.Drawing.Color.FromArgb(150, 150, 150)
            Visual_Access_index = sc.doc.Layers.Find(Visual_Access, True)
            if Visual_Access_index < 0:
                Visual_Access_index = sc.doc.Layers.Add(Visual_Access, col)

            for place in apartment_cells:  
                #Creating Line
                shared_point = Rhino.Geometry.Point3d(current_cell.x, current_cell.y, current_cell.z)
                apartment_point = Rhino.Geometry.Point3d(place[0], place[1], place[2])
                #apartment_point = (cell.x, cell.y, cell.z)
                line = Rhino.Geometry.Line(shared_point, apartment_point)
                line_id = sc.doc.Objects.AddLine(line)
                
                #Putting line on layer
                
                if line_id:
                    ln = sc.doc.Objects.Find(line_id)
                    ln.Attributes.LayerIndex = Visual_Access_index
                    ln.CommitChanges()

        return apartment_cells, surrounding

    #-- Getting direct access cells
    def get_direct_apartment_cells(self, current_cell, cells, share, distance_threshold=1.1):
        apartment_cells = []
        surrounding = 0

        c = 0
        for cell in cells:
            if cell.state == CellState.APARTMENT or cell.state == CellState.GROWTH:
                c += 1
                distance = math.sqrt((cell.x - current_cell.x)**2 + (cell.y - current_cell.y)**2 + (cell.z - current_cell.z)**2)
                if distance < distance_threshold:
                    apartment_cells.append(cell)
                    surrounding += 1
                    if share == 0:
                        print("Zero")
                    if c % 4 == 0 and share == 1: 
                        current_cell.state = CellState.GROWTH
                    if c % 4 == 0 and share == 2: 
                        current_cell.state = CellState.GROWTH
                    
        
        #THIS IS THE SECTION WHERE I DRAW VISUAL ACCESS POINTS
        Physical_Access = "Physical_Access"
        col = System.Drawing.Color.FromArgb(40, 140, 80)
        Physical_Access_index = sc.doc.Layers.Find(Physical_Access, True)
        if Physical_Access_index < 0:
            Physical_Access_index = sc.doc.Layers.Add(Physical_Access, col)

        Future_Growth = "Future_Growth"
        Future_Growth_index = sc.doc.Layers.Find(Future_Growth, True)
        if Future_Growth_index < 0:
            Future_Growth_index = sc.doc.Layers.Add(Future_Growth, col)
        
        Future_Growth_Double = "Future_Growth_Double"
        Future_Growth_Double_index = sc.doc.Layers.Find(Future_Growth_Double, True)
        if Future_Growth_Double_index < 0:
            Future_Growth_Double_index = sc.doc.Layers.Add(Future_Growth_Double, col)
        
             
        for place in apartment_cells:

            #This Is Lines Direct Access
            shared_point = Rhino.Geometry.Point3d(current_cell.x, current_cell.y, current_cell.z)
            apartment_point = Rhino.Geometry.Point3d(place[0], place[1], place[2])
            if share == 0:
                line = Rhino.Geometry.Line(shared_point, apartment_point)
                line_id = sc.doc.Objects.AddLine(line)
                #Putting line on layer
                if line_id:
                    ln = sc.doc.Objects.Find(line_id)
                    ln.Attributes.LayerIndex = Physical_Access_index
                    ln.CommitChanges()
            else:
                if current_cell.state == CellState.GROWTH:  
                    #This is for Boxes of Growth
                    intvl = Rhino.Geometry.Interval(-0.499999, 0.499999)
                    Growthbox_id = None
                    Growthbox2_id = None
                    if share == 1:
                        Growthbox1 = Rhino.Geometry.Box(Rhino.Geometry.Plane(shared_point, Rhino.Geometry.Vector3d.ZAxis), intvl, intvl, intvl)
                        Growthbox_id = sc.doc.Objects.AddBox(Growthbox1)
                    if share == 2:
                        Growthbox2 = Rhino.Geometry.Box(Rhino.Geometry.Plane(shared_point, Rhino.Geometry.Vector3d.ZAxis), intvl, intvl, intvl)
                        Growthbox2_id = sc.doc.Objects.AddBox(Growthbox2)

                    # Add the box to the document on the specified layer
                    if Growthbox_id is not None:
                        Gbox1 = sc.doc.Objects.Find(Growthbox_id) #Finds id, this is a command I could have used a long time ago
                        Gbox1.Attributes.LayerIndex = Future_Growth_index
                        Gbox1.CommitChanges()
                    if Growthbox2_id is not None:    
                        Gbox2 = sc.doc.Objects.Find(Growthbox2_id) #Finds id, this is a command I could have used a long time ago
                        Gbox2.Attributes.LayerIndex = Future_Growth_Double_index
                        Gbox2.CommitChanges()
                #if share == 1:
                    #current_cell.state == CellState.SHARED
            

        
        return True
    
    def Shared(self):
        s = -1
        while s < 3:
            s += 1
            for i in range(self.XBdim):
                for j in range(self.YBdim):
                    for k in range(self.ZBdim):
                        cell = self.matrix[i][j][k]
                        if cell.isEmpty():

                            # Check surrounding cells
                            surrounding_cells = []
                            for x in range(max(0, i-1), min(self.XBdim, i+2)):
                                for y in range(max(0, j-1), min(self.YBdim, j+2)):
                                    for z in range(max(0, k-1), min(self.ZBdim, k+2)):
                                        if (x, y, z) != (i, j, k):
                                            surrounding_cells.append(self.matrix[x][y][z])
                                                
                            share = s 
                            Direct = self.get_direct_apartment_cells(cell, surrounding_cells, share)
                            if s == 0:
                                apartment_cells, surrounding = self.get_surrounding_apartment_cells(cell, surrounding_cells)
                                cell.state = CellState.SHARED
                                b = surrounding
                                print("DRAW")
                                cell.draw(b)  
                                cell.state = CellState.EMPTY
                            #if cell.state == CellState.GROWTH:
                                #cell.state = CellState.EMPTY


            '''
                            share = 1
                            s += 1
                            if s == 2:
                                if cell.state != CellState.GROWTH:
                                    cell.state = CellState.SHARED
                                b = surrounding
                                cell.draw(b)
                                '''
                         

    
    '''
    def SharedDouble(self):
        for i in range(self.XBdim):
            for j in range(self.YBdim):
                for k in range(self.ZBdim):
                    cell = self.matrix[i][j][k]
                    if cell.isEmpty():

                        # Check surrounding cells
                        surrounding_cells2 = []
                        for x in range(max(0, i-1), min(self.XBdim, i+2)):
                            for y in range(max(0, j-1), min(self.YBdim, j+2)):
                                for z in range(max(0, k-1), min(self.ZBdim, k+2)):
                                    if (x, y, z) != (i, j, k):
                                        surrounding_cells2.append(self.matrix[x][y][z])
                                        
                        
                        apartment_cells, surrounding = self.get_surrounding_apartment_cells(cell, surrounding_cells2)
                        Direct = self.get_direct_apartment_cells(cell, surrounding_cells2)
    '''
                        
                        

                        

    
            


#-------------- Run the actual code ----------------#



construct_apts = ConstructApts(XB, YB, ZB)
construct_apts.construct_apartments()
construct_apts.Shared()
#construct_apts.Shared()
#construct_apts.SharedDouble()

#draw into Rhino

