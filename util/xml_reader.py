import xml.etree.ElementTree as ET
import csv 
import requests
import pandas as pd

def parse_treasury_direct_xml(xml_file, root_tag):
    """Parses a TreasuryDirect XML file and returns a dictionary of data."""
    tree = ET.parse(xml_file)
    root = tree.getroot()
    data = {}
    items=[]
    # Extract relevant data from the XML (adjust based on your specific XML structure)
    #PendingOfficialAnnouncement
    for element in root.findall(f"./{root_tag}"):  # Find all elements in the XML
        for child in element:             
            tag = child.tag
            text = child.text
            data[tag] = text       
        items.append(data)     
    return items

if __name__ == "__main__":
    url= 'https://www.treasurydirect.gov/xml/PendingAuctions.xml'
    path= "c:\\data\\"
    xml_file = "c:\\data\\td_pendingauctions.xml"  
    
    data = parse_treasury_direct_xml(xml_file,'PendingOfficialAnnouncement')
    df= pd.DataFrame(data)
    # Print the extracted data
  