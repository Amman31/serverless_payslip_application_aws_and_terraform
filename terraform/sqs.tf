resource "aws_sqs_queue" "xml-into-pdf-queue" {
  name = "xml-into-pdf-queue"

  policy = <<POLICY
  {
    "Version": "2012-10-17",
    "Statement": [
      {
        "Effect": "Allow",
        "Principal": "*",
        "Action": "sqs:SendMessage",
        "Resource": "arn:aws:sqs:*:*:xml-into-pdf-queue",
        "Condition": {
          "ArnEquals": {
           "aws:SourceArn":     
              "${aws_s3_bucket.interim-xml-storage-aws.arn}" 
           }
        }
      }
    ]
  }
  POLICY
}

