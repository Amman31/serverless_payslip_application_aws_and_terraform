// Bucket - 1: XSL storage bucket
// This is the bucket that stores the .xsl file (XML styling file)

resource "aws_s3_bucket" "xslstorage-aws" {
  bucket = "xslstorage-aws"

  tags = {
    Name        = "xslstorage-aws"
    Environment = "Dev"
  }
}

resource "aws_s3_object" "AWS_Payslip" {
  bucket = aws_s3_bucket.xslstorage-aws.bucket
  key    = "payslip_2.0.2.xsl"
  source = "../files/payslip_2.0.2.xsl"
}

////////////////////////////////////////////////

// Bucket - 2: PDF storage bucket
//This is the bucket that stores the converted pdf file from lambda function (XML to PDF)

resource "aws_s3_bucket" "payslip-pdf-storage-aws" {
  bucket = "payslip-pdf-storage-aws"

  tags = {
    Name        = "payslip-pdf-storage-aws"
    Environment = "Dev"
  }
}

////////////////////////////////////////////////

// Bucket - 3: Interim XML storage bucket
//This is the bucket that temporarily stores the XML file from the Employer (through api)

resource "aws_s3_bucket" "interim-xml-storage-aws" {
  bucket = "interim-xml-storage-aws"

  tags = {
    Name        = "interim-xml-storage-aws"
    Environment = "Dev"
  }
}

resource "aws_s3_bucket_notification" "s3_notification" {
  bucket = aws_s3_bucket.interim-xml-storage-aws.id

  queue {
    queue_arn     = aws_sqs_queue.xml-into-pdf-queue.arn
    events        = ["s3:ObjectCreated:*"]
  }
}

////////////////////////////////////////////////
