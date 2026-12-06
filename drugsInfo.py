import requests
import streamlit as st
import pandas as pd
import plotly.express as px


baseUrl = "https://api.fda.gov/drug/shortages.json"

def drugsData():
  drugsList = []
  skip = 0
  drugCount = 1000
  while drugCount == 1000:
    endpoint = baseUrl + "?limit=1000&skip=" + str(skip)
    response = requests.get(endpoint)
    data = response.json()
    drugs = data["results"]
    for drug in drugs:
      drugsList.append(drug)
    drugCount = len(drugs)
    skip += 1000 
  return drugsList

def filteredDrugData(medications):
  filteredDrugs = []
  for med in medications:
    year = None
    if "initial_posting_date" in med:
      date = med["initial_posting_date"]
    else:
      date = ""
    if date != "":
      parts = date.split("/")
      if len(parts) == 3:
        if parts[2].isdigit():
          year = int(parts[2])
    if "generic_name" in med:
      genericName = med["generic_name"]
    else:
      genericName = "Unknown"
    if "status" in med:
      status = med["status"]
    else:
      status = "Unknown"
    if "shortage_reason" in med:
      reason = med["shortage_reason"]
    else:
      reason = "Unknown"
    brandNames = []
    if "openfda" in med:
      openfda = med["openfda"]
      if "brand_name" in openfda:
        brandNames = openfda["brand_name"]
      else:
        brandNames = []
    if "company_name" in med:
        company = med["company_name"]
    else:
        company = "Unknown"
    if "dosage_form" in med:
        dosageForm = med["dosage_form"]
    else:
        dosageForm = "Unknown"
    if "update_date" in med:
        update = med["update_date"]
    else:
        update = "Unknown"
    filteredDrug = {"generic_name": genericName, "brand_names": brandNames, "initial_posting_date": year, "status": status, "shortage_reason": reason, "company_name": company, "dosage_form": dosageForm, "update_date": update}
    filteredDrugs.append(filteredDrug)
  return filteredDrugs

def filterByMed(medications, name):
  drugMatches = []
  genericMatches = []
  name = name.strip().lower()
  for med in medications:
      genericName = med["generic_name"].strip().lower()
      if name == genericName:
          if genericName not in genericMatches:
              genericMatches.append(genericName)
      for brand in med["brand_names"]:
          if name == brand.strip().lower():
              if genericName not in genericMatches and genericName != "unknown" and genericName:
                  genericMatches.append(genericName)
  for med in medications:
      genericName = med["generic_name"].strip().lower()
      if genericName in genericMatches:
          drugMatches.append(med)
      else:
          for brand in med["brand_names"]:
              if name == brand.strip().lower():
                  drugMatches.append(med)
                  break
  return drugMatches

def filterByYear(medications, start, end):
    drugMatches = []
    for med in medications:
        year = med["initial_posting_date"]
        if year != None:
            if start <= year and year <= end:
                drugMatches.append(med)
    return drugMatches

def getMedNames(medications):
    medNames = []
    for med in medications:
        genericName = med["generic_name"]
        if genericName.lower() not in medNames and genericName.lower() != "unknown":
            medNames.append(genericName.lower())
        for brand in med["brand_names"]:
            if brand.lower() not in medNames and brand:
                medNames.append(brand.lower())
    medNames.sort()
    return medNames

def getRange(medications):
    yearsList = []
    for med in medications:
        year = med["initial_posting_date"]
        if year != None:
            yearsList.append(year)

    if yearsList:
        yearsList.sort()
        startYear = yearsList[0]
        endYear = yearsList[-1]
        return (startYear, endYear)
    else:
        return (None, None)
   
          
