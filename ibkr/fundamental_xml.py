from ib_insync import IB, Stock
from bs4 import BeautifulSoup as bs
from xml.etree import ElementTree as ET
#https://github.com/Lussskki/InteractiveBrokersApi/blob/master/fundametal-data.py
''' Tags
CoIDs
Issues
CoGeneralInfo
TextInfo
contactInfo
webLinks
peerInfo
officers
Ratios
ForecastData
'''
ib = IB()
ib.connect('127.0.0.1', 7496, clientId=105)

stock = Stock('AAPL', 'SMART', 'USD')

# Specify the report type (e.g., 'ReportSnapshot')
report_type = 'ReportSnapshot'

try:
    # Request fundamental data
    fundamentals = ib.reqFundamentalData(stock, report_type)
    print(fundamentals)
    root = ET.fromstring(fundamentals)
    data = {}
    items=[]
    # Extract relevant data from the XML (adjust based on your specific XML structure)
    #PendingOfficialAnnouncement
    for element in root.findall("./Ratio"):  # Find all elements in the XML
        for child in element:             
            tag = child.tag
            text = child.text
            data[tag] = text       
        items.append(data)    
    print(items) 

    #for child in root:
    #    print(child.tag)
    # Check the type of data returned
    if isinstance(fundamentals, str):
        # Use the lxml parser with features="xml"
        content = bs(fundamentals, "lxml-xml")
    else:
        print(f"Unexpected data type received: {type(fundamentals)}")

except Exception as e:
    print(f"Error retrieving fundamental data: {e}")

finally:
    # Disconnect from TWS or IB Gateway
    ib.disconnect()