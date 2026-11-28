import sys
import win32com.client
import pythoncom

sw = win32com.client.Dispatch("SldWorks.Application")
doc = sw.ActiveDoc
if not doc:
    template = r"C:\Program Files\SOLIDWORKS Corp\SOLIDWORKS\lang\english\Tutorial\Part.prtdot"
    doc = sw.NewDocument(template, 0, 0, 0)

empty_callout = win32com.client.VARIANT(pythoncom.VT_DISPATCH, None)

for name in ["Front Plane", "Front", "Top Plane", "Top", "Right Plane", "Right", "Mặt phẳng chính diện", "Mặt phẳng trên", "Mặt phẳng phải"]:
    res = doc.Extension.SelectByID2(name, "PLANE", 0, 0, 0, False, 0, empty_callout, 0)
    print(f"SelectByID2('{name}'): {res}")
    if res:
        doc.ClearSelection2(True)
