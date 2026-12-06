# Lab 4: Agent page
# TODO: Rename this file to fit your page. Keep the number at the front.
#
# Your chatbot again, but now the agent can call your own Python functions as tools
# (see "Giving Your Agent Tools" on Canvas).
# It should:
#   - include at least 2 data-processing functions for your API, written by you, with type
#     hints and docstrings (the agent reads these to decide when to use each tool)
#   - include at least 2 extra tools, which you may build with help from AI. Base these tools
#     on the "cool things to do" in your Dream Project Plan (see "Building Tools for Your Plan" on Canvas)
#   - leave a comment on each tool, and any other code, that AI helped you write
#   - give your tools to a Pydantic AI Agent with tools=[...]
#   - use Streamlit's chat elements, remember the conversation, and use try/except
#   - show what the agent did: which tools it called, and a display of their results
#     (see "Displaying What the Agent Does" on Canvas)

import requests
import streamlit as st
import pandas as pd
import drugsInfo
import plotly.express as px
from pydantic_ai import Agent
import os
from pydantic_ai.messages import ToolCallPart, ToolReturnPart
#Page setup
st.set_page_config(
    page_title="PharmaBot AI Agent",
    page_icon="💊",
    layout="wide"
)

st.title("💊 PharmaBot AI Agent")

st.write("Explore FDA drug shortages and pharmaceutical supply chains with an AI-powered assistant.")

st.info("This chatbot provides educational information and does not provide medical advice.")

#Gemini API key
os.environ["GOOGLE_API_KEY"] = st.secrets["GOOGLE_API_KEY"]
# Your tools go here (You must define your tools before your agent!):
def getDrugShortageFacts(name: str) -> dict:
    """Find shortage facts for the specific selected medication name inputted.

    Use this tool whenever user asks about ONE medication.
    
    Examples:
    - Tell me about Adderall.
    - What is the status of Vyvanse?
    
    Args:
        medications: List of filtered drug shortage records.
        name: Generic or brand name of medication
    """
    unfilteredData = drugsInfo.drugsData()
    medications = drugsInfo.filteredDrugData(unfilteredData)
    drugMatch = drugsInfo.filterByMed(medications, name)
    if len(drugMatch) == 0:
        return {"message": "No shortage records found for " + name}
    genericName = drugMatch[0]["generic_name"]
    brandNames = drugMatch[0]["brand_names"]
    listingDetails = []
    for listing in drugMatch:
       listingDetails.append({"company": listing["company_name"],"initial_posting": listing["initial_posting_date"],"status": listing["status"],"shortage_reason": listing["shortage_reason"],"dosage_form": listing["dosage_form"],"last_update": listing["update_date"]})
    yearCounts = {}
    for listing in drugMatch:
        year = listing["initial_posting_date"]
        if year not in yearCounts:
            yearCounts[year] = 0
        yearCounts[year] += 1
    return {"generic_name": genericName, "brand_names": brandNames, "totalListings": len(drugMatch), "yearlyListings": yearCounts, "listingDetails": listingDetails}


def getDrugByYear(year: int) -> list:
    """Look up medications that have their shortage listings initially posted in the selected year.

    Use this tool only when users are asking for medication about a specific year.

    Example:
    Look for a medication that was in shortage in 2024.
    
    Args:
        year: Year that user selected to look at
    """
    unfilteredData = drugsInfo.drugsData()
    medications = drugsInfo.filteredDrugData(unfilteredData)
    drugMatchesByYear = drugsInfo.filterByYear(medications, year, year)
    drugsDict = {}
    for drug in drugMatchesByYear:
      genericName = drug["generic_name"]
      name = genericName.lower()
      if name != "unknown" and name != "":
        if name not in drugsDict:
          drugsDict[name] = {"generic_name": genericName, "brand_names":[], "listings": 0, "statuses":[]}
        drugsDict[name]["listings"] += 1
        for brand in drug["brand_names"]:
            if brand not in drugsDict[name]["brand_names"]:
                drugsDict[name]["brand_names"].append(brand)
        status = drug["status"]
        if status not in drugsDict[name]["statuses"]:
          drugsDict[name]["statuses"].append(status)
    drugsList = []
    for genericName in drugsDict:
        drugsList.append(drugsDict[genericName])
    if len(drugsList) == 0:
        return []
    return drugsList

# AI-assisted tool
def compareDrugShortages(medication1: str, medication2: str) -> dict:
    """Compare FDA shortage records for two medications.

    Use this tool only when user asks to compare TWO medications.

    Example:
    Compare Adderall and Vyvanse

    Do not use this tool when the user asks about only one medication.
    Never invent a second medication.

    Args:
        medication1: First medication's generic or brand name, e.g. "Adderall".
        medication2: Second medication's generic or brand name, e.g. "Insulin".
    """

    # check user inputted two different medication names
    medication1 = medication1.strip()
    medication2 = medication2.strip()

    if medication1 == "" or medication2 == "":
        return {"error": "Please enter two medication names."}

    if medication1.lower() == medication2.lower():
        return {"error": "Please enter two different medications."}

    baseUrl = "https://api.fda.gov/drug/shortages.json"

    medicationNames = [medication1, medication2]
    summaries = []

    # get FDA records for each medication
    for medicationName in medicationNames:

        # look for med name (generic, proprietary, and overlapping brand names)
        searchQuery = (
            'generic_name:"' + medicationName + '"'
            ' OR proprietary_name:"' + medicationName + '"'
            ' OR openfda.brand_name:"' + medicationName + '"'
        )

        try:
            response = requests.get(
                baseUrl,
                params={"search": searchQuery, "limit": 1000},
                timeout=15
            )

            # 404 response indicates no matching records
            if response.status_code == 404:
                records = []
            else:
                response.raise_for_status()
                data = response.json()

                if "results" in data:
                    records = data["results"]
                else:
                    records = []

        except requests.exceptions.RequestException as error:
            return {
                "error": "Unable to retrieve FDA data for " + medicationName,
                "details": str(error)
            }

        except ValueError:
            return {
                "error": "The FDA returned an invalid response for " + medicationName
            }
        
        # create containers for info we collect 
        genericNames = []
        brandNames = []
        statusCounts = {}
        reasonCounts = {}
        companies = []
        yearlyCounts = {}
        listingDetails = []

        # process each medication record
        for record in records:

            # collect generic names
            if "generic_name" in record:
                genericName = record["generic_name"]
            else:
                genericName = "Unknown"

            if genericName != "Unknown" and genericName not in genericNames:
                genericNames.append(genericName)

            # collect proprietary brand names
            if "proprietary_name" in record:
                brandName = record["proprietary_name"]
            else:
                brandName = ""

            if brandName != "" and brandName not in brandNames:
                brandNames.append(brandName)

            # collect overlapping brand names when available
            if "openfda" in record:
                openFDA = record["openfda"]

                if "brand_name" in openFDA:
                    for brand in openFDA["brand_name"]:
                        if brand not in brandNames:
                            brandNames.append(brand)

            # count shortage statuses
            if "status" in record:
                status = record["status"]
            else:
                status = "Unknown"

            if status not in statusCounts:
                statusCounts[status] = 0

            statusCounts[status] += 1

            # count shortage reasons
            if "shortage_reason" in record:
                reason = record["shortage_reason"]
            else:
                reason = "Not reported"

            if reason == "":
                reason = "Not reported"

            if reason not in reasonCounts:
                reasonCounts[reason] = 0
            reasonCounts[reason] += 1

            # collect companies
            if "company_name" in record:
                company = record["company_name"]
            else:
                company = "Unknown"

            if company != "Unknown" and company not in companies:
                companies.append(company)

            # count listings by initial posting year
            if "initial_posting_date" in record:
                postingDate = record["initial_posting_date"]
            else:
                postingDate = "Unknown"

            if postingDate != "Unknown":
                dateParts = postingDate.split("/")

                if len(dateParts) == 3 and dateParts[2].isdigit():
                    year = int(dateParts[2])

                    if year not in yearlyCounts:
                        yearlyCounts[year] = 0

                    yearlyCounts[year] += 1

            # collect details for each listing
            if "dosage_form" in record:
                dosageForm = record["dosage_form"]
            else:
                dosageForm = "Unknown"

            if "availability" in record:
                availability = record["availability"]
            else:
                availability = "Not reported"

            listingDetails.append({
                "posting_date": postingDate,
                "status": status,
                "reason": reason,
                "company": company,
                "dosage_form": dosageForm,
                "availability": availability
            })

        # structure the information for medication in summary
        medicationSummary = {
            "medication_name": medicationName,
            "generic_names": genericNames,
            "brand_names": brandNames,
            "total_listings": len(records),
            "status_counts": statusCounts,
            "reason_counts": reasonCounts,

            "companies": companies,
            "yearly_listings": yearlyCounts,
            "listing_details": listingDetails
        }

        summaries.append(medicationSummary)

    # separate two medication summaries
    firstSummary = summaries[0]
    secondSummary = summaries[1]

    firstCount = firstSummary["total_listings"]
    secondCount = secondSummary["total_listings"]

    # determine which medication has more listings
    if firstCount > secondCount:
        moreListings = medication1
        listingDifference = firstCount - secondCount
    elif secondCount > firstCount:
        moreListings = medication2
        listingDifference = secondCount - firstCount
    else:
        moreListings = "Same number of listings"
        listingDifference = 0

    # find shortage reasons shared by both medications
    sharedReasons = []

    for reason in firstSummary["reason_counts"]:
        if reason != "Not reported":
            if reason in secondSummary["reason_counts"]:
                sharedReasons.append(reason)

    # find companies shared with both medications
    sharedCompanies = []

    for company in firstSummary["companies"]:
        if company in secondSummary["companies"]:
            sharedCompanies.append(company)

    # return all comparison results
    return {
        "medication1": firstSummary,
        "medication2": secondSummary,
        "comparison": {
            "medication_with_more_listings": moreListings,
            "listing_count_difference": listingDifference,
            "shared_shortage_reasons": sharedReasons,
            "shared_companies": sharedCompanies
        }
    }

 #AI-assisted tool
def getShortReasons(year:int) -> dict:
    """Find and count FDA-reported shortage reasons for 
    medications initially listed in a slected year.
    
    Args:
        year: Initial posting year to analyze.
        """
    unfilteredData = drugsInfo.drugsData()
    medications = drugsInfo.filteredDrugData(unfilteredData)
    matches = drugsInfo.filterByYear(medications, year, year)
    
    reasonCounts = {}
    
    for drug in matches:
        reason = drug.get("shortage_reason", "Unknown")
        
        if reason not in reasonCounts:
            reasonCounts[reason] = 0
            
        reasonCounts[reason] += 1
        
    return {
        "year": year,
        "total_listings": len(matches),
        "shortage_reasons": reasonCounts
    }
# Your agent goes here:
def display_tools(messages):
    calls = []
    results = []
    
    for message in messages:
        for part in message.parts:
            if isinstance(part, ToolCallPart):
                calls.append(part)
            elif isinstance(part, ToolReturnPart):
                results.append(part)

    with st.expander("Explore AI Tool Activity"):
        col1, col2 = st.columns(2)
        col1.metric("Tool Calls", len(calls))
        col2.metric("Results Received", len(results))

        tab1, tab2 = st.tabs(["Tool Calls", "Tool Results"])
        with tab1:
            if not calls:
                st.write("No tool calls made.")               
            for part in calls:
                st.write("**Tool:**", part.tool_name)
                st.write("**Arguments:**")
                st.write(part.args)
                               
        with tab2:
            if not results:
                st.write("No tool results received.")
                               
            for part in results:
                with st.container(border=True):
                    st.write("**Tool:**", part.tool_name)
                    st.write(part.content)

def yearChart(drugsList):
    if len(drugsList) == 0:
        st.warning("No shortage listings found for this year.")
        return
    drugsDF = pd.DataFrame(drugsList)
    barChart = px.bar(
        drugsDF,
        x="listings",
        y="generic_name",
        title="Shortage Listings by Medication"
    )
    st.plotly_chart(barChart, use_container_width=True)

  
agent = Agent(
    "google-gla:gemini-3.5-flash-lite",
    instructions=(
        "You are PharmBot, a friendly educational assistant. "
        "You specialize in prescription drug shortages, pharmacy, and pharmaceutical supply chains. "
        "Keep your responses clear and easy to understand. "
        "Stay on topic and do not provide medical advice. "
        "If the user asks about ONE medication, use "
        "getDrugShortageFacts. "
        "If the user asks to find medications listed in a "
        "particular year, use getDrugByYear. "
        "If the user explicitly asks to compare TWO medications, "
        "use compareDrugShortages. "
        "Never use compareDrugShortages for a question about "
        "only one medication. Never create a second medication. "
       "If the user asks about shortage reasons for a particular year, "
       "use getShortReasons. "
       "Do not invent statistics or current shortage information. "
       "If no data is available, inform the user. "
       
    ),
    tools=[getDrugShortageFacts, getDrugByYear, compareDrugShortages, getShortReasons]
)

    
# Inititalize conversation history
if "agent_chat_messages" not in st.session_state:
    st.session_state.agent_chat_messages = []
    
if "agent_message_history" not in st.session_state:
    st.session_state.agent_message_history = []
    
#Display previous messages
for message in st.session_state.agent_chat_messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])
        
        if "tool_messages" in message:
            display_tools(message["tool_messages"])
            
        
# Get user input
prompt = st.chat_input("Ask PharmBot a question about FDA drug shortages...")

# Generate a response from the agent
if prompt:
    # Display the user's message
    with st.chat_message("user"):
        st.write(prompt)
        
    # save the user's message to the session state
    st.session_state.agent_chat_messages.append({"role": "user", "content": prompt})
    
        
    tool_messages = []
    # generate the agent's response
    with st.chat_message("assistant"):
        try:
            with st.spinner("PharmBot is thinking..."):
                result = agent.run_sync(
                    prompt,
                    message_history=st.session_state.agent_message_history,
                    model_settings={"timeout": 60}
                )
            
            response = result.output
            tool_messages = result.new_messages()
        
            for message in tool_messages:
                for part in message.parts:
                    if isinstance(part, ToolReturnPart):
                        if part.tool_name == "getDrugByYear":
                            yearChart(part.content)
    
            # Save conversation history to the session state
            st.session_state.agent_message_history = result.all_messages()
            
        except Exception as e:
            print(type(e).__name__, str(e))
            response = "Sorry, something went wrong. Please try again."
            
        st.markdown(response)
        display_tools(tool_messages)
            
      
        
        # save the agent's response to the session state
        st.session_state.agent_chat_messages.append({"role": "assistant", "content": response, "tool_messages": tool_messages})
