import uuid
import hashlib
import psycopg2
import json
import jwt
import boto3
from datetime import datetime, timedelta, timezone

def get_website_url_from_s3():
    try:
        # Initialize S3 client
        s3_client = boto3.client('s3')
        
        # Get JSON file from S3
        response = s3_client.get_object(Bucket='website-address', Key='website-address.json')
        json_content = response['Body'].read().decode('utf-8')
        
        # Parse JSON
        data = json.loads(json_content)
        
        # Extract website URL
        website_url = data.get('url')
        
        return website_url
    except Exception as e:
        print("Error:", e)
        return None


# This function generates secretkey for Employers, Employees and banks
def generate_api_key():
    random_uuid = uuid.uuid4()
    hashed_uuid = hashlib.sha256(random_uuid.bytes).hexdigest()
    api_key = hashed_uuid[:29] + uuid.uuid4().hex
    return api_key


def generate_jwt(employeeSecretKey):
    secret_key = 'secret_key'

    expiration_time = datetime.now(timezone.utc) + timedelta(minutes=10)

    payload = {
        'employeeSecretKey': employeeSecretKey,
        'exp': expiration_time
    }

    # Generate the JWT token
    return jwt.encode(payload, secret_key, algorithm='HS256')


# database connection
def connectDB():
    try:
        connection = psycopg2.connect(
            host='postgres_hst',
            port="23485",
            database="defaultdb",
            user="avnadmin",
            password="hasdbhguwrygibuwhgeb9uwbteg73b734b6"
        )

        cursor = connection.cursor()

        return cursor, connection

    except psycopg2.Error as e:
        print("Error connecting to PostgreSQL:", e)


def createISVTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS ISV (
                                    isvID SERIAL PRIMARY KEY,
                                    isvName VARCHAR(255) NOT NULL,
                                    isvSecretAPIKey VARCHAR(255) UNIQUE NOT NULL);""")


def createEmployerTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Employers (
                                    employerYtunnus VARCHAR(255) PRIMARY KEY,
                                    isvID INTEGER NOT NULL REFERENCES ISV(isvID),
                                    employerName VARCHAR(255) NOT NULL);""")
    

def createEmployeeTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Employees (
                                employeeID VARCHAR(255) PRIMARY KEY,
                                employerYtunnus VARCHAR(255) NOT NULL REFERENCES Employers(employerYtunnus),
                                bankCode VARCHAR(255) NOT NULL REFERENCES Banks(bankCode),
                                firstName VARCHAR(255) NOT NULL,
                                lastName VARCHAR(255) NOT NULL,
                                employeeSecretKey VARCHAR(255) UNIQUE NOT NULL);""")
    

def createBankTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Banks (
                                bankCode VARCHAR(255) PRIMARY KEY,
                                bankName VARCHAR(255) NOT NULL,
                                bankApiKey VARCHAR(255) UNIQUE NOT NULL);""")


# This function adds new ISV to the system by the admin
def add_isv_by_admin(event):
    try:
        request_body = json.loads(event['body'])
        isvName = request_body.get('isvName')

        if not all([isvName]):
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing fields'})
            }

        cursor, connection = connectDB()

        createISVTable(cursor)

        while True:
            api_key = generate_api_key()
            cursor.execute("SELECT COUNT(*) FROM ISV WHERE isvSecretAPIKey = %s", (api_key,))
            count = cursor.fetchone()[0]
            if count == 0:
                break

        cursor.execute("""INSERT INTO ISV (isvName, isvSecretAPIKey)
                            VALUES (%s, %s)""",
                        (isvName, api_key))
        connection.commit()

        cursor.close()
        connection.close()

        return {
            'statusCode': 201,
            'body': json.dumps({'message': 'ISV added successfully'})
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
    

# This function lists all the isv in the admin panel
def get_isvs_by_admin():
    try:
        cursor, connection = connectDB()

        createISVTable(cursor)

        cursor.execute("SELECT * FROM ISV")
        isvs = cursor.fetchall()

        isv_list = []
        for isv in isvs:
            isv_dict = {
                'isvID': isv[0],
                'isvName': isv[1],
                'isvSecretAPIKey': isv[2]
            }
            isv_list.append(isv_dict)

        cursor.close()
        connection.close()

        return {
            "statusCode": 200,
            "body": json.dumps(isv_list)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


# This function lists all the employers in the admin panel upon clicking on any ISV
def get_employers_by_admin(event):
    isvID = event['pathParameters']['isvID']

    try:
        cursor, connection = connectDB()

        createEmployerTable(cursor)

        cursor.execute("SELECT * FROM Employers WHERE isvID = %s", (isvID,))
        employers = cursor.fetchall()

        employer_list = []
        for employer in employers:
            employer_dict = {
                'employerYtunnus': employer[0],
                'employerName': employer[2]
            }
            employer_list.append(employer_dict)

        cursor.close()
        connection.close()

        return {
            "statusCode": 200,
            "body": json.dumps(employer_list)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
    

# This function lists all the employees in the admin panel upon clicking on any employers
def get_employees_by_admin(event):
    employerYTunnus = event['pathParameters']['employerYTunnus']

    try:
        cursor, connection = connectDB()

        website_url = get_website_url_from_s3()

        createEmployeeTable(cursor)

        cursor.execute("SELECT * FROM Employees WHERE employerYTunnus = %s", (employerYTunnus,))
        employees = cursor.fetchall()

        employees_list = []
        for employee in employees:
            employee_dict = {
                    'employeeID': employee[1],
                    'firstName': employee[4],
                    'lastName': employee[5],
                    'accessLink': f'{website_url}/redirect/{generate_jwt(employee[6])}'
                }
            employees_list.append(employee_dict)

        cursor.close()
        connection.close()

        return {
            "statusCode": 200,
            "body": json.dumps(employees_list)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


# This function adds new banks to the system by the admin
def add_banks_by_admin(event):
    try:
        body = json.loads(event['body'])
        bankCode = body.get('bankCode')
        bankName = body.get('bankName')

        if not all([bankCode, bankName]):
            return {
                'statusCode': 400,
                'body': json.dumps({'error': 'Missing fields'})
            }

        cursor, connection = connectDB()

        createBankTable(cursor)

        while True:
            api_key = generate_api_key()
            cursor.execute("SELECT COUNT(*) FROM Banks WHERE bankApiKey = %s", (api_key,))
            count = cursor.fetchone()[0]
            if count == 0:
                break

        cursor.execute("""INSERT INTO Banks (bankCode, bankName, bankApiKey)
                            VALUES (%s, %s, %s)""",
                        (bankCode, bankName, api_key))
        connection.commit()

        cursor.close()
        connection.close()

        return {
            'statusCode': 201,
            'body': json.dumps({'message': 'Bank added successfully'})
        }


    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
    

# This function lists all the banks in the admin panel
def get_banks_by_admin():
    try:
        cursor, connection = connectDB()

        createBankTable(cursor)

        cursor.execute("SELECT * FROM Banks")
        banks = cursor.fetchall()

        bank_list = []
        for bank in banks:
            bank_dict = {
                'bankCode': bank[0],
                'bankName': bank[1],
                'bankApiKey': bank[2]
            }
            bank_list.append(bank_dict)

        cursor.close()
        connection.close()

        return {
            "statusCode": 200,
            "body": json.dumps(bank_list)
        }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }
    

# This function returns specific employee when the banks make an api reuest to https://www.aws-serverless-payslip-sending-app.com/bank/employee/<bankApiKey>/<bankAccountNo>
# The bank has to give bank api key and employees bank account number in the api as a parameter.
def get_employees_by_bank(event):
    bankApiKey = event['pathParameters']['bankApiKey']
    employeeID = event['pathParameters']['employeeID']

    try:
        cursor, connection = connectDB()

        website_url = get_website_url_from_s3()

        # Fetch the bank code associated with the bankApiKey
        cursor.execute("SELECT bankCode FROM Banks WHERE bankApiKey = %s", (bankApiKey,))
        bankCode = cursor.fetchone()

        if bankCode:
            bank_code = bankCode[0]  # Extracting the bank code from the tuple

            cursor.execute("SELECT * FROM Employees WHERE bankCode = %s AND employeeID = %s", (bank_code, employeeID))
            employee = cursor.fetchone()

            if employee:
                employee_detail = {
                    'employeeID': employee[1],
                    'employerYtunnus': employee[2],
                    'firstName': employee[4],
                    'lastName': employee[5],
                    'accessLink': f'{website_url}/redirect/{generate_jwt(employee[6])}'
                }

                cursor.close()
                connection.close()

                return {
                    "statusCode": 200,
                    "body": json.dumps(employee_detail)
                }
            
            else:
                print("No employee found with the specified bank account number.")
            
        else:
            return {
                'statusCode': 404,
                'body': json.dumps({'message': 'Bank not found.'})
            }

    except Exception as e:
        return {
            'statusCode': 500,
            'body': json.dumps({'error': str(e)})
        }


# This function takes jwt and returns employeesecretkey and expiry time 
def decode_jwt(token):
    try:
        secret_key = 'ufahbdsfbhubaeyDGSad53y#HGE684bsnadhiba8ye263523hb2h4%yrergbswrwe2246sbdadugyazADGHQEAHSZ5asdga'
        decoded_payload = jwt.decode(token, secret_key, algorithms=['HS256'])
        if decoded_payload:
            return decoded_payload
        else:
            return None
    except jwt.ExpiredSignatureError:
        return None  # Token has expired
    except jwt.InvalidTokenError:
        return None 


# This function gives the employers list for the payslip page
def get_employers_by_admin_and_bank(event):
    token = event['pathParameters']['jsonwebtoken']

    decoded_payload = decode_jwt(token)

    if decoded_payload:
        try:
            cursor, connection = connectDB()

            cursor.execute("SELECT employeeID FROM Employees WHERE employeeSecretKey = %s", (decoded_payload['employeeSecretKey'],))
            employee = cursor.fetchone()

            if employee:
                employeeID = employee[0]

                cursor.execute("SELECT * FROM Employees WHERE employeeID = %s", (employeeID,))
                employees = cursor.fetchall()

                employer_list = []
                for employee in employees:

                    cursor.execute("SELECT employerName FROM Employers WHERE employerYtunnus = %s", (employee[2],))
                    employerName = cursor.fetchone()[0]

                    employer_dict = {
                        'employerYtunnus': employee[2],
                        'employerName': employerName
                    }
                    employer_list.append(employer_dict)


                cursor.close()
                connection.close()

                return {
                        'statusCode': 200,
                        'body': json.dumps(employer_list)
                    }
            else:
                return {
                        'statusCode': 404,
                        'body': json.dumps({'Message': 'Employer not found'})
                    }
        except Exception as e:
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }
    else:
        return {
            'statusCode': 401,
            'body': json.dumps({'message': 'Invalid or expired token'})
        }


# This function is used to fetch payslips for admin and bank users   
def get_payslips_by_admin_and_bank(event):
    s3 = boto3.client('s3')

    token = event['pathParameters']['jsonwebtoken']
    employerYtunnus = event['pathParameters']['employerYtunnus']

    decoded_payload = decode_jwt(token)

    if decoded_payload:
        def generate_pdf_download_link(bucket_name, key):
            url = s3.generate_presigned_url(
                ClientMethod='get_object',
                Params={'Bucket': bucket_name, 'Key': key},
                ExpiresIn=3600
            )
            return url
        
        try:
            cursor, connection = connectDB()

            cursor.execute("SELECT employeeID FROM Employees WHERE employeeSecretKey = %s", (decoded_payload['employeeSecretKey'],))
            employee = cursor.fetchone()

            if employee:
                employee_ID = employee[0]

                cursor.execute("SELECT * FROM Payslips WHERE employeeID = %s AND employerYtunnus = %s ORDER BY created_at DESC", (employee_ID, employerYtunnus))
                payslips = cursor.fetchall()

                payslip_list = []
                for payslip in payslips:
                    payslip_dict = {
                        'employeeID': payslip[1],
                        'payPeriod': payslip[3],
                        'pdfDownloadLink': generate_pdf_download_link('payslip-pdf-storage-aws', payslip[5]),
                    }
                    payslip_list.append(payslip_dict)

                cursor.close()
                connection.close()

                return {
                        'statusCode': 200,
                        'body': json.dumps(payslip_list)
                    }
            else:
                return {
                        'statusCode': 404,
                        'body': json.dumps({'Message': 'Employee not found'})
                    }
        except Exception as e:
            return {
                'statusCode': 500,
                'body': json.dumps({'error': str(e)})
            }
    else:
        return {
            'statusCode': 401,
            'body': json.dumps({'message': 'Invalid or expired token'})
        }
    

def handler(event, context):
    path = event["routeKey"].split(' ')[1]
    method = event["routeKey"].split(' ')[0]

    if path == '/admin/isv' and method == 'GET':
        return get_isvs_by_admin()
    elif path == '/admin/isv' and method == 'POST':
        return add_isv_by_admin(event)
    elif path == r'/admin/employers/{isvID}' and method == 'GET':
        return get_employers_by_admin(event)
    elif path == r'/admin/employees/{employerYTunnus}' and method == 'GET':
        return get_employees_by_admin(event)
    elif path == '/admin/banks' and method == 'GET':
        return get_banks_by_admin()
    elif path == '/admin/banks' and method == 'POST':
        return add_banks_by_admin(event)
    elif path == r'/bank/employee/{bankApiKey}/{employeeID}' and method == 'GET':
        return get_employees_by_bank(event)
    elif path == r'/adminandusers/employers/{jsonwebtoken}' and method == 'GET':
        return get_employers_by_admin_and_bank(event)
    elif path == r'/adminandusers/payslips/{jsonwebtoken}/{employerYtunnus}' and method == 'GET':
        return get_payslips_by_admin_and_bank(event)
