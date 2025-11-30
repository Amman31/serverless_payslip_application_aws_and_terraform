# Server Payslip Sending Application with AWS and Terraform

A serverless AWS-based application for processing and delivering employee payslips. The system receives XML payslip files from employers (ISVs), converts them to PDF format, and provides secure access to employees through banks or an admin panel. Infastructure as a code technology like terraform is used to automatically create AWS infastructures.

## Architecture Overview

![AWS Architecture](aws_architecture.png)

The application is built on AWS serverless architecture, utilizing Lambda functions, S3 buckets, SQS queues, API Gateway, and PostgreSQL database.

## How It Works

### Workflow

1. **XML Submission**: Employers (ISVs) submit payslip XML files via API Gateway endpoint
2. **Processing**: The XML file is validated, parsed, and stored in an interim S3 bucket
3. **Database Updates**: Employee, employer, and payslip information is stored in PostgreSQL
4. **Queue Trigger**: S3 event notification triggers an SQS queue
5. **PDF Conversion**: Lambda function processes the XML, converts it to PDF using XSL transformation
6. **Storage**: Final PDF is stored in a dedicated S3 bucket
7. **Access**: Employees can access payslips through secure JWT-based links provided by banks or admin panel

## Components

### Lambda Functions

#### 1. **xml-into-s3** (`lambda_functions/xml-into-s3/`)
- **Purpose**: Receives XML payslip files from employers via API Gateway
- **Functionality**:
  - Validates ISV API key
  - Parses XML to extract employee, employer, and payslip data
  - Stores data in PostgreSQL database (Employees, Employers, Payslips tables)
  - Uploads XML file to interim S3 bucket
- **Dependencies**: `boto3`, `psycopg2-binary`

#### 2. **xml-into-pdf** (`lambda_functions/xml-into-pdf/`)
- **Purpose**: Converts XML payslips to PDF format
- **Functionality**:
  - Triggered by SQS queue when XML is uploaded to S3
  - Downloads XML and XSL template from S3
  - Transforms XML to XHTML using XSLT
  - Converts XHTML to PDF
  - Uploads PDF to final storage bucket
  - Deletes temporary XML file
- **Dependencies**: `lxml`, `xhtml2pdf`, `boto3`

#### 3. **backendapi** (`lambda_functions/backendapi/`)
- **Purpose**: Handles all backend API requests for admin panel and bank integrations
- **Functionality**:
  - ISV management (add, list)
  - Employer management (list by ISV)
  - Employee management (list by employer, generate access links)
  - Bank management (add, list)
  - Payslip retrieval with secure presigned URLs
  - JWT token generation and validation
- **Dependencies**: `boto3`, `psycopg2-binary`, `pyjwt`

### AWS Infrastructure

#### S3 Buckets
- **xslstorage-aws**: Stores XSL template file for PDF conversion
- **interim-xml-storage-aws**: Temporary storage for incoming XML files
- **payslip-pdf-storage-aws**: Final storage for converted PDF payslips
- **website-address**: Stores website URL configuration

#### SQS Queue
- **xml-into-pdf-queue**: Triggers PDF conversion Lambda when XML is uploaded

#### API Gateway
- **xml-into-s3-api**: HTTP API for receiving XML files from employers
- **backend-api**: HTTP API for admin and bank endpoints

#### Database (PostgreSQL)
- **ISV Table**: Independent Software Vendors
- **Employers Table**: Company information
- **Employees Table**: Employee details with secret keys
- **Banks Table**: Bank information and API keys
- **Payslips Table**: Payslip metadata and PDF file references

## API Endpoints

### XML Submission
```
POST /xml-into-s3/{isvSecretAPIKey}
```
Receives base64-encoded XML payslip file from employer.

### Admin Endpoints
```
GET    /admin/isv                          # List all ISVs
POST   /admin/isv                          # Add new ISV
GET    /admin/employers/{isvID}            # List employers by ISV
GET    /admin/employees/{employerYTunnus}  # List employees by employer
GET    /admin/banks                        # List all banks
POST   /admin/banks                        # Add new bank
```

### Bank Endpoints
```
GET /bank/employee/{bankApiKey}/{employeeID}  # Get employee details and access link
```

### User Endpoints
```
GET /adminandusers/employers/{jsonwebtoken}                    # Get employers for employee
GET /adminandusers/payslips/{jsonwebtoken}/{employerYtunnus}   # Get payslips for employee
```

## Security Features

- **API Key Authentication**: ISVs and banks use secret API keys
- **JWT Tokens**: Time-limited (10 minutes) tokens for employee access links
- **Presigned URLs**: Secure, time-limited S3 download links for PDFs
- **Database Validation**: All entities validated before processing

## Technologies Used

- **AWS Lambda**: Serverless compute for processing
- **AWS S3**: Object storage for files
- **AWS SQS**: Message queue for event-driven processing
- **AWS API Gateway**: RESTful API endpoints
- **PostgreSQL**: Relational database (hosted on Aiven)
- **Python 3.11**: Programming language
- **Terraform**: Infrastructure as Code
- **Docker**: Containerization for Lambda functions
- **XSLT**: XML transformation for PDF generation

## Deployment

### Prerequisites
- AWS CLI configured
- Terraform installed
- Docker installed
- AWS account with appropriate permissions

### Infrastructure Setup

1. **Configure Terraform Variables**
   ```bash
   # Edit terraform/variables.tf with your AWS account ID
   ```

2. **Initialize Terraform**
   ```bash
   cd terraform
   terraform init
   ```

3. **Deploy Infrastructure**
   ```bash
   terraform plan
   terraform apply
   ```

### Lambda Function Deployment

Each Lambda function is containerized using Docker:

1. **Build Docker Images**
   ```bash
   # For each lambda function
   cd lambda_functions/xml-into-s3
   docker build -t xml-into-s3 .
   ```

2. **Push to ECR**
   ```bash
   aws ecr get-login-password --region eu-north-1 | docker login --username AWS --password-stdin <account-id>.dkr.ecr.eu-north-1.amazonaws.com
   docker tag xml-into-s3:latest <account-id>.dkr.ecr.eu-north-1.amazonaws.com/xml-into-s3-repo:latest
   docker push <account-id>.dkr.ecr.eu-north-1.amazonaws.com/xml-into-s3-repo:latest
   ```

3. **Update Lambda Function**
   ```bash
   # Terraform will automatically update Lambda functions when image URI changes
   terraform apply
   ```

## Database Schema

### ISV Table
- `isvID` (SERIAL PRIMARY KEY)
- `isvName` (VARCHAR)
- `isvSecretAPIKey` (VARCHAR, UNIQUE)

### Employers Table
- `employerYtunnus` (VARCHAR, PRIMARY KEY)
- `isvID` (INTEGER, FOREIGN KEY)
- `employerName` (VARCHAR)

### Employees Table
- `employeeUniqueIdentifier` (VARCHAR, PRIMARY KEY)
- `employeeID` (VARCHAR)
- `employerYtunnus` (VARCHAR, FOREIGN KEY)
- `bankCode` (VARCHAR, FOREIGN KEY)
- `firstName` (VARCHAR)
- `lastName` (VARCHAR)
- `employeeSecretKey` (VARCHAR, UNIQUE)

### Banks Table
- `bankCode` (VARCHAR, PRIMARY KEY)
- `bankName` (VARCHAR)
- `bankApiKey` (VARCHAR, UNIQUE)

### Payslips Table
- `payslipID` (SERIAL PRIMARY KEY)
- `employeeID` (VARCHAR)
- `employerYtunnus` (VARCHAR, FOREIGN KEY)
- `payPeriod` (VARCHAR)
- `bankCode` (VARCHAR)
- `pdfFileName` (VARCHAR, UNIQUE)
- `created_at` (TIMESTAMP)

## Usage Example

### Submitting a Payslip (ISV)
```bash
curl -X POST \
  https://<api-gateway-url>/xml-into-s3/{isvSecretAPIKey} \
  -H 'Content-Type: application/json' \
  -d @payslip.xml
```

### Accessing Payslip (Employee)
1. Employee receives JWT token link from bank or admin
2. Link format: `https://<website-url>/redirect/{jwt_token}`
3. Token is validated and employee can view payslips
4. PDFs are accessible via presigned URLs (valid for 1 hour)

## Notes

- All Lambda functions use Python 3.11 runtime
- XSL template must be uploaded to `xslstorage-aws` bucket
- Database credentials are configured in Lambda environment
- JWT secret key is hardcoded (should be moved to AWS Secrets Manager in production)
- Website URL is stored in S3 bucket `website-address`

## License

[Add your license information here]

