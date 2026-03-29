#!/usr/bin/python3
import random
import os
from bs4 import BeautifulSoup
import requests
import sys
import csv
from datetime import datetime
from difflib import SequenceMatcher

args = ((" ".join([x for x in sys.argv if "-" not in x])).lower().split(" "))[1::]

to_station = None


if len(args) >= 1:
    station = args[0]
if len(args) >= 2:
    to_station = args[1]

switches = "".join([x for x in sys.argv if "-" in x])

if "-h" in switches or "--help" in switches or len(args) == 0:
    print("""USAGE: trains [OPTIONS] [FROM] [TO]
        -h, --help      Print these instructions
        -n, --numbers   Print the loco/unit number of the train working each service
                        (not recommended for slow connections!)
        -r, --headcode  Print the reporting number (headcode) of each service
                        (not recommended for slow connections!)
        -t, --time      Print the time at the top (HH:MM)
        -p, --plain     Do not print the names of FROM and TO""")
        
    sys.exit(0)

number = ("n" in switches or "--number" in switches)
repnum = ("r" in switches or "--headcode" in switches)
plain = ("p" in switches or "--plain" in switches)
time = ("t" in switches or "--time" in switches)

if time:
    now = datetime.now()
    current_time = now.strftime("%H:%M")
    print(current_time)

station_data = {}
name_to_code = {}
codes = []

script_dir = os.path.dirname(os.path.abspath(__file__))

with open(f"{script_dir}/stations.csv", "r") as sfd:
    reader = csv.reader(sfd)
    for row in reader:
        code, station_name, lat, lon = row
        codes.append(code.strip())
        station_data[code.strip()] = station_name.strip()
        name_to_code[station_name.strip().lower()] = code.strip().lower()


def station_lookup(query):
    if len(query) == 3 and query.lower() in codes:
        return (query, station_data[query])
    elif query in station_data.values() or query in [x.lower() for x in station_data.values()] or len([x for x in station_data.values() if x.lower().startswith(query.lower())]) == 1: # lookup by name
        try:
            return (name_to_code[query.lower()], query)
        except:
            print("Invalid station.")
            sys.exit(1)
    
    # fuzzy:
    results = [(code, name) for code, name in station_data.items() if any([x.startswith(query.lower()) for x in name.lower()]) or any([x.startswith(query.lower()) for x in name.lower().split(" ")])] # so "wate" matches "London Waterloo"

    

    if len(results) == 1:
        return results[0]
    elif len(results) > 1:
        print("Ambiguous query:")
        for code, name in results:
            print(f"{code.upper()}    :    {name}")
        print("> ", end="")
        inp = input().lower()
        if inp:
            return station_lookup(inp)
    elif len(results) == 0:
        print("Invalid")
        sys.exit(0)

code, name = station_lookup(station.lower().strip())

url = f"https://www.realtimetrains.co.uk/search/simple/gb-nr:{code.upper()}"
if to_station:
    to_code, to_name = station_lookup(to_station.lower().strip())
    url = f"https://www.realtimetrains.co.uk/search/simple/gb-nr:{code.upper()}/to/gb-nr:{to_code.upper()}"

name = name[0].upper()[0]+name[1:]

if (not plain) and to_station:
    to_name = to_name[0].upper()[0]+to_name[1:]
    print(f"Services from {name} to {to_name}:")
elif not plain:
    print(f"Services from {name}:")

response = requests.get(url)
soup = BeautifulSoup(response.text, "html.parser")

try:
    services = soup.find("div", class_="servicelist").find_all("a", class_="service")
except:
    print("No services found.")
    sys.exit(1)

for s in services:
    href_raw = s["href"]
    if "tickets" in href_raw:
        continue
    time = s.find("div", class_="time").text
    loca = s.find("div", class_="location").find("span").text
    addi = s.find("div", class_="addl").contents[0].strip()

    platform_tag = s.find("div", class_="platformbox")

    if "bus" in str(platform_tag):
        plat = "Bus"
    elif "triangle" in str(platform_tag):
        plat = " "
    else:
        try:
            plat = platform_tag.find("div").find("span").text
        except:
            plat = " "

    if number or repnum:
        href = "https://www.realtimetrains.co.uk"+href_raw[:href_raw.find("#")]+"/detailed"
        detresp = requests.get(href)
        detsoup = BeautifulSoup(detresp.text, "html.parser")
        try:
            trainID = detsoup.find("span", class_="identity").text
        except:
            trainID = None
        try:
            headcode = detsoup.find("div", class_="header").text[0:4]
        except:
            headcode = None

        if headcode == "" or headcode == None or len(headcode) != 4:
            headcode = "    "

        if trainID and headcode and number and repnum:
            print("{:<4} {:<4} {:<30} {:<40} {:<3} {:<7}".format(headcode, time, loca[:30], addi, plat, trainID))
            continue
        elif trainID and number:
            print("{:<4} {:<30} {:<40} {:<3} {:<7}".format(time, loca[:30], addi, plat, trainID))
            continue
        elif headcode and repnum:
            print("{:<4} {:<4} {:<30} {:<40} {:<3}".format(headcode, time, loca[:30], addi, plat))
        else:
            print("{:<4} {:<30} {:<40} {:<3}".format(time, loca[:30], addi, plat))

    else:
        print("{:<4} {:<30} {:<40} {:<3}".format(time, loca[:30], addi, plat))
