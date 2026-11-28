import win32com.client

sw = win32com.client.Dispatch("SldWorks.Application")
doc = sw.ActiveDoc
if doc:
    feat = doc.FirstFeature()
    while feat:
        print(f"Feature: '{feat.Name}' (Type: '{feat.GetTypeName2()}')")
        feat = feat.GetNextFeature()
