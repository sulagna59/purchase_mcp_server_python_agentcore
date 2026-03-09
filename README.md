# Purchase MCP Server - AgentCore Deployment

Maritime purchase, budget, and expense management MCP server for AWS Bedrock AgentCore Runtime.

## Tools (12)

- **universal_purchase_search** - Full-text search over purchase requisition and order data
- **universal_budget_search** - Full-text search over vessel budget data
- **universal_expense_search** - Full-text search over vessel expense data
- **get_complete_vessel_purchase_requisition_data** - Export all purchase requisitions for a vessel
- **get_complete_vessel_budget_data** - Export all budget records for a vessel
- **get_complete_vessel_expense_data** - Export all expense records for a vessel
- **get_complete_fleet_purchases** - Export all purchase records for a fleet
- **get_complete_fleet_budgets** - Export all budget records for a fleet
- **get_complete_fleet_expenses** - Export all expense records for a fleet
- **fleet_procurement_and_budget_information** - Fleet procurement and budget curated data
- **get_vessel_purchase_order_information** - Vessel purchase order curated data
- **get_vessel_budget_expense_information** - Vessel budget and expense curated data

## Deployment

### Prerequisites

- AWS CLI configured with appropriate credentials
- Docker installed and running
- Python 3.10+

### Environment Variables

Set the following before deploying:

```bash
export QA_MONGO_URI="mongodb+srv://..."
export QA_DB_NAME="..."
export USERS_MONGO_URI="mongodb+srv://..."
export USERS_DB_NAME="..."
export FLEET_DISTRIBUTION_MONGO_URI="mongodb+srv://..."
export FLEET_DISTRIBUTION_DB_NAME="..."
export GROUP_DETAILS_MONGO_URI="mongodb+srv://..."
export GROUP_DETAILS_DB_NAME="..."
export TYPESENSE_HOST="..."
export TYPESENSE_API_KEY="..."
export SNAPSHOT_URL="..."
export JWT_TOKEN="..."
export COMPANY_NAME="..."
```

### Option 1: CLI Deployment (Simplified)

```bash
cd scripts
./deploy_agentcore.sh
```

### Option 2: Python SDK Deployment (Advanced)

```bash
cd scripts
./deploy_all.sh
```

Or step-by-step:

```bash
python scripts/01_setup_cognito.py
python scripts/02_configure_runtime.py
python scripts/03_deploy.py
python scripts/04_test_deployment.py
```

### Cleanup

```bash
python scripts/05_cleanup.py
```

## Docker (Local Build)

```bash
docker build -t purchase-mcp-server .
docker run -p 8000:8000 --env-file .env purchase-mcp-server
```
