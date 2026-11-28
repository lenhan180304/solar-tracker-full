import pcbnew

board = pcbnew.BOARD()
shape = pcbnew.PCB_SHAPE(board)
shape.SetShape(pcbnew.SHAPE_T_SEGMENT)
shape.SetStart(pcbnew.VECTOR2I(pcbnew.FromMM(10.0), pcbnew.FromMM(10.0)))
shape.SetEnd(pcbnew.VECTOR2I(pcbnew.FromMM(20.0), pcbnew.FromMM(10.0)))
shape.SetWidth(pcbnew.FromMM(1.0))
shape.SetLayer(pcbnew.B_Mask)
board.Add(shape)
print("Successfully created PCB_SHAPE on B_Mask with width 1.0mm!")
