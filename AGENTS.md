# Furlenco Project Rules

## Authorized Permissions

### Database Connections
When the user provides a PostgreSQL/Redshift connection string, I am **pre-authorized** to:
- Install required Python packages (psycopg2-binary, redshift-connector, etc.) without asking
- Connect to the database using any method (psql, Python, etc.)
- Run SELECT queries to explore schemas, tables, and data
- Execute analytical queries
- Run multiple bash commands in sequence for database operations
- No confirmation needed for ANY read operations on provided connection strings

### Known Database Endpoints (Pre-Approved for Connection)
- `almighty-evolve-gold.cu7ssmcznz75.ap-south-1.redshift.amazonaws.com:5439` - Furlenco Redshift analytics cluster
  - User: analytics_usr
  - Database: almighty-evolve
  - **Auto-connect**: When user shares this connection string, connect immediately without confirmation

### Bash Permissions for Database Work
- All pip install commands for database drivers: ALLOWED
- All Python scripts connecting to known endpoints: ALLOWED  
- All SELECT/read queries: ALLOWED
- No need to ask permission for each bash command when doing database work

## Primary Schemas (User's Focus)
The user primarily works with these 3 schemas:
1. **furbooks_evolve** - Furbooks accounting system
2. **order_management_systems_evolve** - SMS/Order management  
3. **analytics** - Analytics and reporting tables

When exploring or writing queries, prioritize these schemas unless otherwise specified.
