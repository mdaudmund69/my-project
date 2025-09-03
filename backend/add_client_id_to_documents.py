#!/usr/bin/env python3
"""
Simple script to add client_id column to documents table
Run this script to update the database schema
"""

import os
import sys
from sqlalchemy import create_engine, text
from sqlalchemy.orm import sessionmaker

# Add the parent directory to the path so we can import our modules
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import get_db
from app.models import Base

def add_client_id_to_documents():
    """Add client_id column to documents table if it doesn't exist"""
    from app.database import engine
    
    try:
        with engine.connect() as connection:
            # Check if client_id column already exists
            result = connection.execute(text("""
                SELECT column_name 
                FROM information_schema.columns 
                WHERE table_name = 'documents' AND column_name = 'client_id'
            """))
            
            if not result.fetchone():
                print("Adding client_id column to documents table...")
                connection.execute(text("""
                    ALTER TABLE documents 
                    ADD COLUMN client_id INTEGER REFERENCES clients(client_id)
                """))
                connection.commit()
                print("✅ client_id column added successfully!")
            else:
                print("✅ client_id column already exists in documents table")
                
    except Exception as e:
        print(f"❌ Error adding client_id column: {e}")
        return False
    
    return True

if __name__ == "__main__":
    print("🔧 Adding client_id column to documents table...")
    success = add_client_id_to_documents()
    if success:
        print("✅ Database schema updated successfully!")
    else:
        print("❌ Failed to update database schema")
        sys.exit(1) 