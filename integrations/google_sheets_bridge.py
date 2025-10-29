#!/usr/bin/env python3
"""
Google Sheets Bridge for Tableau Public Integration

This module provides a bridge between the risk analytics API and Google Sheets,
allowing Tableau Public to access live risk data through Google Sheets as a connector.
"""

import os
import json
import time
from datetime import datetime
from typing import Dict, List, Any
import logging

# Google Sheets API imports
from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

# Local imports
from api.server import calculate_asset_risk
from ingestion.scheduler import sample_assets

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Google Sheets API scopes
SCOPES = ['https://www.googleapis.com/auth/spreadsheets']

class GoogleSheetsBridge:
    """
    Bridge between Risk Analytics API and Google Sheets for Tableau Public integration
    """
    
    def __init__(self, spreadsheet_id: str, credentials_file: str = None):
        self.spreadsheet_id = spreadsheet_id
        self.credentials_file = credentials_file or 'credentials.json'
        self.service = None
        self.token_file = 'token.json'
        
        # Risk data structure for Google Sheets
        self.risk_columns = [
            'Timestamp',
            'Asset_ID',
            'Asset_Name',
            'Asset_Type',
            'Capacity_MW',
            'State',
            'Latitude',
            'Longitude',
            'Wind_Ramp_Risk',
            'Solar_Surprise_Risk',
            'Performance_MAPE_Risk',
            'Geo_Hazard_Risk',
            'DSM_Penalty_Risk',
            'Overall_Risk',
            'Risk_Level',
            'Alert_Status'
        ]
        
        self.setup_sheets_service()
    
    def setup_sheets_service(self):
        """Setup Google Sheets API service"""
        creds = None
        
        # Load existing credentials
        if os.path.exists(self.token_file):
            creds = Credentials.from_authorized_user_file(self.token_file, SCOPES)
        
        # If no valid credentials, get them
        if not creds or not creds.valid:
            if creds and creds.expired and creds.refresh_token:
                creds.refresh(Request())
            else:
                if not os.path.exists(self.credentials_file):
                    raise FileNotFoundError(
                        f"Credentials file {self.credentials_file} not found. "
                        "Please download it from Google Cloud Console."
                    )
                
                flow = InstalledAppFlow.from_client_secrets_file(
                    self.credentials_file, SCOPES
                )
                creds = flow.run_local_server(port=0)
            
            # Save credentials for next run
            with open(self.token_file, 'w') as token:
                token.write(creds.to_json())
        
        self.service = build('sheets', 'v4', credentials=creds)
        logger.info("Google Sheets service initialized successfully")
    
    def create_risk_sheet(self, sheet_name: str = "Live_Risk_Data") -> str:
        """Create a new sheet for risk data"""
        try:
            # Check if sheet already exists
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()
            
            existing_sheets = [sheet['properties']['title'] for sheet in spreadsheet['sheets']]
            
            if sheet_name in existing_sheets:
                logger.info(f"Sheet '{sheet_name}' already exists")
                return sheet_name
            
            # Create new sheet
            requests = [{
                'addSheet': {
                    'properties': {
                        'title': sheet_name,
                        'gridProperties': {
                            'rowCount': 1000,
                            'columnCount': len(self.risk_columns)
                        }
                    }
                }
            }]
            
            body = {'requests': requests}
            response = self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body=body
            ).execute()
            
            logger.info(f"Created new sheet: {sheet_name}")
            return sheet_name
            
        except HttpError as error:
            logger.error(f"Error creating sheet: {error}")
            raise
    
    def setup_sheet_headers(self, sheet_name: str):
        """Setup column headers in the sheet"""
        try:
            range_name = f"{sheet_name}!A1:Q1"
            values = [self.risk_columns]
            
            body = {'values': values}
            
            self.service.spreadsheets().values().update(
                spreadsheetId=self.spreadsheet_id,
                range=range_name,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            # Format header row
            requests = [{
                'repeatCell': {
                    'range': {
                        'sheetId': self.get_sheet_id(sheet_name),
                        'startRowIndex': 0,
                        'endRowIndex': 1,
                        'startColumnIndex': 0,
                        'endColumnIndex': len(self.risk_columns)
                    },
                    'cell': {
                        'userEnteredFormat': {
                            'backgroundColor': {'red': 0.9, 'green': 0.9, 'blue': 0.9},
                            'textFormat': {'bold': True}
                        }
                    },
                    'fields': 'userEnteredFormat(backgroundColor,textFormat)'
                }
            }]
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={'requests': requests}
            ).execute()
            
            logger.info("Sheet headers setup completed")
            
        except HttpError as error:
            logger.error(f"Error setting up headers: {error}")
            raise
    
    def get_sheet_id(self, sheet_name: str) -> int:
        """Get sheet ID by name"""
        try:
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=self.spreadsheet_id
            ).execute()
            
            for sheet in spreadsheet['sheets']:
                if sheet['properties']['title'] == sheet_name:
                    return sheet['properties']['sheetId']
            
            raise ValueError(f"Sheet '{sheet_name}' not found")
            
        except HttpError as error:
            logger.error(f"Error getting sheet ID: {error}")
            raise
    
    def calculate_risk_level(self, risk_score: float) -> str:
        """Convert risk score to risk level"""
        if risk_score >= 0.7:
            return 'Critical'
        elif risk_score >= 0.5:
            return 'High'
        elif risk_score >= 0.3:
            return 'Medium'
        else:
            return 'Low'
    
    def get_alert_status(self, risk_scores: Dict[str, float]) -> str:
        """Determine alert status based on risk scores"""
        max_risk = max(risk_scores.values()) if risk_scores else 0
        
        if max_risk >= 0.8:
            return 'CRITICAL_ALERT'
        elif max_risk >= 0.6:
            return 'HIGH_ALERT'
        elif max_risk >= 0.4:
            return 'MEDIUM_ALERT'
        else:
            return 'NORMAL'
    
    def update_risk_data(self, sheet_name: str = "Live_Risk_Data"):
        """Update risk data in Google Sheets"""
        try:
            # Calculate current risk data for all assets
            timestamp = datetime.now().isoformat()
            risk_data = []
            
            for asset in sample_assets:
                # Calculate risk scores
                asset_risks = {}
                try:
                    # This would call the actual risk calculation
                    # For now, using sample data
                    asset_risks = {
                        'wind_ramp': 0.25,
                        'solar_surprise': 0.15,
                        'performance_mape': 0.35,
                        'geo_hazard': 0.45,
                        'dsm_penalty': 0.20
                    }
                    
                    # Adjust based on asset type
                    if asset['type'] == 'solar':
                        asset_risks['wind_ramp'] = 0.0
                    elif asset['type'] == 'wind':
                        asset_risks['solar_surprise'] = 0.0
                    
                except Exception as e:
                    logger.warning(f"Error calculating risk for {asset['id']}: {e}")
                    # Use default low risk values
                    asset_risks = {k: 0.1 for k in ['wind_ramp', 'solar_surprise', 'performance_mape', 'geo_hazard', 'dsm_penalty']}
                
                # Calculate overall risk and levels
                overall_risk = max(asset_risks.values()) if asset_risks else 0
                risk_level = self.calculate_risk_level(overall_risk)
                alert_status = self.get_alert_status(asset_risks)
                
                # Prepare row data
                row_data = [
                    timestamp,
                    asset['id'],
                    asset['name'],
                    asset['type'],
                    asset['capacity_mw'],
                    asset['state'],
                    asset['lat'],
                    asset['lon'],
                    asset_risks.get('wind_ramp', 0),
                    asset_risks.get('solar_surprise', 0),
                    asset_risks.get('performance_mape', 0),
                    asset_risks.get('geo_hazard', 0),
                    asset_risks.get('dsm_penalty', 0),
                    overall_risk,
                    risk_level,
                    alert_status
                ]
                
                risk_data.append(row_data)
            
            # Find the next empty row
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.spreadsheet_id,
                range=f"{sheet_name}!A:A"
            ).execute()
            
            next_row = len(result.get('values', [])) + 1
            
            # Update data in batches (max 1000 rows per request)
            batch_size = 100
            for i in range(0, len(risk_data), batch_size):
                batch = risk_data[i:i + batch_size]
                start_row = next_row + i
                end_row = start_row + len(batch) - 1
                
                range_name = f"{sheet_name}!A{start_row}:Q{end_row}"
                
                body = {'values': batch}
                
                self.service.spreadsheets().values().update(
                    spreadsheetId=self.spreadsheet_id,
                    range=range_name,
                    valueInputOption='RAW',
                    body=body
                ).execute()
            
            logger.info(f"Updated {len(risk_data)} asset risk records in Google Sheets")
            
            # Apply conditional formatting based on risk levels
            self.apply_conditional_formatting(sheet_name)
            
            return len(risk_data)
            
        except HttpError as error:
            logger.error(f"Error updating risk data: {error}")
            raise
    
    def apply_conditional_formatting(self, sheet_name: str):
        """Apply conditional formatting based on risk levels"""
        try:
            sheet_id = self.get_sheet_id(sheet_name)
            
            # Risk level column (P)
            requests = [
                {
                    'addConditionalFormatRule': {
                        'rule': {
                            'ranges': [{
                                'sheetId': sheet_id,
                                'startRowIndex': 1,
                                'endRowIndex': 1000,
                                'startColumnIndex': 15,
                                'endColumnIndex': 16
                            }],
                            'booleanRule': {
                                'condition': {
                                    'type': 'TEXT_EQ',
                                    'values': ['Critical']
                                },
                                'format': {
                                    'backgroundColor': {'red': 0.9, 'green': 0.1, 'blue': 0.1}
                                }
                            }
                        }
                    }
                },
                {
                    'addConditionalFormatRule': {
                        'rule': {
                            'ranges': [{
                                'sheetId': sheet_id,
                                'startRowIndex': 1,
                                'endRowIndex': 1000,
                                'startColumnIndex': 15,
                                'endColumnIndex': 16
                            }],
                            'booleanRule': {
                                'condition': {
                                    'type': 'TEXT_EQ',
                                    'values': ['High']
                                },
                                'format': {
                                    'backgroundColor': {'red': 0.9, 'green': 0.5, 'blue': 0.1}
                                }
                            }
                        }
                    }
                }
            ]
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=self.spreadsheet_id,
                body={'requests': requests}
            ).execute()
            
            logger.info("Conditional formatting applied")
            
        except HttpError as error:
            logger.error(f"Error applying conditional formatting: {error}")
    
    def get_sheet_url(self, sheet_name: str = "Live_Risk_Data") -> str:
        """Get public URL for the sheet"""
        return f"https://docs.google.com/spreadsheets/d/{self.spreadsheet_id}/edit#gid={self.get_sheet_id(sheet_name)}"
    
    def run_continuous_update(self, update_interval_minutes: int = 15):
        """Run continuous updates to Google Sheets"""
        sheet_name = self.create_risk_sheet()
        self.setup_sheet_headers(sheet_name)
        
        logger.info(f"Starting continuous updates every {update_interval_minutes} minutes")
        logger.info(f"Sheet URL: {self.get_sheet_url(sheet_name)}")
        
        try:
            while True:
                try:
                    updated_count = self.update_risk_data(sheet_name)
                    logger.info(f"Updated {updated_count} records at {datetime.now()}")
                    
                    time.sleep(update_interval_minutes * 60)
                    
                except Exception as e:
                    logger.error(f"Error during update: {e}")
                    time.sleep(60)  # Wait 1 minute before retrying
                    
        except KeyboardInterrupt:
            logger.info("Stopping continuous updates")

def main():
    """Main function to demonstrate Google Sheets bridge"""
    
    # Configuration
    SPREADSHEET_ID = os.getenv('GOOGLE_SHEETS_SPREADSHEET_ID', 'your-spreadsheet-id-here')
    CREDENTIALS_FILE = os.getenv('GOOGLE_SHEETS_CREDENTIALS', 'credentials.json')
    UPDATE_INTERVAL = int(os.getenv('UPDATE_INTERVAL_MINUTES', '15'))
    
    try:
        # Initialize bridge
        bridge = GoogleSheetsBridge(SPREADSHEET_ID, CREDENTIALS_FILE)
        
        # Run one-time update
        sheet_name = bridge.create_risk_sheet()
        bridge.setup_sheet_headers(sheet_name)
        bridge.update_risk_data(sheet_name)
        
        print(f"Google Sheets bridge initialized successfully!")
        print(f"Sheet URL: {bridge.get_sheet_url(sheet_name)}")
        print(f"Tableau Public can now connect to this sheet as a data source.")
        
        # Optionally run continuous updates
        if os.getenv('RUN_CONTINUOUS_UPDATES', 'false').lower() == 'true':
            bridge.run_continuous_update(UPDATE_INTERVAL)
            
    except Exception as e:
        logger.error(f"Error in Google Sheets bridge: {e}")
        raise

if __name__ == "__main__":
    main()