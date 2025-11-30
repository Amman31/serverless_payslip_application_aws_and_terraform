import json
import base64
import boto3
import uuid
import hashlib
import xml.etree.ElementTree as ET
import psycopg2
s3 = boto3.client('s3')


def connectDB():
    try:
        connection = psycopg2.connect(
            host='pg_host',
            port="23485",
            database="defaultdb",
            user="avnadmin",
            password="oguaehrobg8y3b847gbf83fgh8374h"
        )


        cursor = connection.cursor()

        return cursor, connection

    except psycopg2.Error as e:
        print("Error connecting to PostgreSQL:", e)


def generate_api_key():
    random_uuid = uuid.uuid4()
    hashed_uuid = hashlib.sha256(random_uuid.bytes).hexdigest()
    api_key = hashed_uuid[:29] + uuid.uuid4().hex
    return api_key


def createEmployerTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Employers (
                                    employerYtunnus VARCHAR(255) PRIMARY KEY,
                                    isvID INTEGER NOT NULL REFERENCES ISV(isvID),
                                    employerName VARCHAR(255) NOT NULL);""")


def createEmployeeTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Employees (
                                employeeUniqueIdentifier VARCHAR(255) PRIMARY KEY,
                                employeeID VARCHAR(255),
                                employerYtunnus VARCHAR(255) NOT NULL REFERENCES Employers(employerYtunnus),
                                bankCode VARCHAR(255) NOT NULL REFERENCES Banks(bankCode),
                                firstName VARCHAR(255) NOT NULL,
                                lastName VARCHAR(255) NOT NULL,
                                employeeSecretKey VARCHAR(255) UNIQUE NOT NULL);""")


def createPayslipTable(cursor):
    cursor.execute("""CREATE TABLE IF NOT EXISTS Payslips (
                                payslipID SERIAL PRIMARY KEY,
                                employeeID VARCHAR(255) NOT NULL,
                                employerYtunnus VARCHAR(255) NOT NULL REFERENCES Employers(employerYtunnus),
                                payPeriod VARCHAR(255) NOT NULL,
                                bankCode VARCHAR(255) NOT NULL,
                                pdfFileName VARCHAR(255) UNIQUE NOT NULL,
                                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP);""")
    

def handler(event, context):
    cursor, connection = connectDB()

    isvSecretAPIKey = event['pathParameters']['isvSecretAPIKey']

    cursor.execute("SELECT * FROM ISV WHERE isvSecretAPIKey = %s", (isvSecretAPIKey,))
    isv = cursor.fetchone()

    if isv:
        binary_data = event['body']
        xml_data = base64.b64decode(binary_data)

        try:
            root = ET.fromstring(xml_data)
            employerYTunnus = root.find(".//PartyIdentificationId/Value").text
            employerName = root.find(".//Payer").text
            employeeID = root.find(".//Employee/Identity/EmployeeIdentity/PersonID").text
            bankcode = root.find(".//DeliveryChannel/DeliveryInfo/BankCode").text
            firstname = root.find(".//Employee/EmployeeName/ForeName").text
            lastname = root.find(".//Employee/EmployeeName/SurName").text
            payperiod = root.find(".//PayPeriod/Period/PeriodCode").text

            cursor.execute("SELECT * FROM Banks WHERE bankCode = %s", (bankcode,))
            bank = cursor.fetchone()

            if bank:
                pdf_filename = f'{employeeID}_{employerYTunnus}_{payperiod.replace(" ", "")}.pdf'

                employeeUniqueIdentifier = employeeID + employerYTunnus

                ## Adding to database:

                #Adding employers
                createEmployerTable(cursor)

                cursor.execute("SELECT * FROM Employers WHERE employerYtunnus = %s", (employerYTunnus,))
                employerExists = cursor.fetchone()

                if not employerExists:
                    cursor.execute("""INSERT INTO Employers (employerYtunnus, isvID, employerName)
                                    VALUES (%s, %s, %s)""", (employerYTunnus, isv[0], employerName))
                    connection.commit()
                    print('Employer added successfully.')

                # Adding employees

                createEmployeeTable(cursor)

                while True:
                    api_key = generate_api_key()
                    cursor.execute("SELECT COUNT(*) FROM Employees WHERE employeeSecretKey = %s", (api_key,))
                    count = cursor.fetchone()[0]
                    if count == 0:
                        break

                cursor.execute("SELECT * FROM Employees WHERE employeeUniqueIdentifier = %s", (employeeUniqueIdentifier,))
                employeeExists = cursor.fetchone()

                if not employeeExists:
                    cursor.execute("""INSERT INTO Employees (employeeUniqueIdentifier, employeeID, employerYtunnus, bankCode, firstName, lastName, employeeSecretKey)
                                    VALUES (%s, %s, %s, %s, %s, %s, %s)""",
                                (employeeUniqueIdentifier, employeeID, employerYTunnus, bankcode, firstname, lastname, api_key))
                    connection.commit()
                    print('Employee added successfully.')

                # Adding payslips

                createPayslipTable(cursor)

                cursor.execute("""INSERT INTO Payslips (employeeID, employerYtunnus, payPeriod, bankCode, pdfFileName)
                                VALUES (%s, %s, %s, %s, %s)""",
                            (employeeID, employerYTunnus, payperiod, bankcode, pdf_filename))
                
                connection.commit()
                print('Payslip added successfully.')

                response = s3.put_object(
                    Body=xml_data,
                    Bucket='interim-xml-storage-aws',
                    Key=f'{employeeID}_{employerYTunnus}_{payperiod.replace(" ", "")}.xml',
                )

                cursor.close()
                connection.close()

                return {
                    'statusCode': 200,
                    'body': json.dumps('File uploaded successfully!')
                }

            else:
                return {
                    'statusCode': 404,
                    'body': json.dumps('The bank given in the xml file is not added in our system.')
                }
                
            
        except AttributeError as e:
            return {
                'statusCode': 400,
                'body': json.dumps(f'Error: {str(e)}')
            }
        except Exception as e:
            return {
                'statusCode': 500,
                'body': json.dumps(f'Error: {str(e)}')
            }
    else:
        return {
            'statusCode': 404,
            'body': json.dumps('Employer was not found!')
        }
