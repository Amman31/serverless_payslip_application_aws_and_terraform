from io import BytesIO
from lxml import etree
from xhtml2pdf import pisa
import boto3
import json


def transform_xml_to_xhtml(xml_content, xsl_content):
    xml_tree = etree.fromstring(xml_content)
    xsl_tree = etree.fromstring(xsl_content)
    transform = etree.XSLT(xsl_tree)
    result_tree = transform(xml_tree)
    return result_tree

def convert_xhtml_to_pdf(xhtml_content):
    pdf_data = BytesIO()
    pisa.CreatePDF(xhtml_content, dest=pdf_data)
    return pdf_data.getvalue()

def download_from_s3(bucket_name, object_key):
    s3 = boto3.client('s3')
    response = s3.get_object(Bucket=bucket_name, Key=object_key)
    return response['Body'].read()

def upload_to_s3(pdf_content, bucket_name, object_key):
    s3 = boto3.client('s3')
    s3.put_object(Body=pdf_content, Bucket=bucket_name, Key=object_key)

def delete_from_s3(bucket_name, object_key):
    s3 = boto3.client('s3')
    s3.delete_object(Bucket=bucket_name, Key=object_key)


def handler(event, context):
    s3_bucket_pdf = "payslip-pdf-storage-aws"
    s3_bucket_xsl = "xslstorage-aws"
    s3_xsl_object_key = "payslip_2.0.2.xsl"

    try:
        for record in event['Records']:
            message_body = json.loads(record['body'])
            s3_event = message_body['Records'][0]['s3']
            bucket_name = s3_event['bucket']['name']
            object_key = s3_event['object']['key']
            pdf_name = f'{object_key.split(".xml")[0]}.pdf'

            xml_content = download_from_s3(bucket_name, object_key)
            xsl_content = download_from_s3(s3_bucket_xsl, s3_xsl_object_key)
            xhtml_content = transform_xml_to_xhtml(xml_content, xsl_content)
            pdf_content = convert_xhtml_to_pdf(xhtml_content)

            if pdf_content:
                upload_to_s3(pdf_content, s3_bucket_pdf, pdf_name)
                print(f"PDF uploaded to S3 bucket")
                delete_from_s3(bucket_name, object_key)
            else:
                delete_from_s3(bucket_name, object_key)
                print("PDF generation failed.")

    except Exception as e:
        delete_from_s3(bucket_name, object_key)
        print(e)

