// Lambda Function - 1: XML to S3
// This is the lambda function that takes the xml file from the api and sends it to interim xml storage.

resource "aws_lambda_function" "xml-into-s3" {
  function_name = "xml-into-s3"
  image_uri      = "${var.account_id}.dkr.ecr.eu-north-1.amazonaws.com/xml-into-s3-repo:latest"
  package_type   = "Image" 
  role        = aws_iam_role.lambda_execution_role_xml_into_s3.arn
  publish     = true
  timeout     = 30
}

resource "aws_iam_role" "lambda_execution_role_xml_into_s3" {
  name = "lambda_execution_role_xml_into_s3"

  assume_role_policy = jsonencode({
    Version = "2012-10-17",
    Statement = [
      {
        Action = "sts:AssumeRole",
        Effect = "Allow",
        Principal = {
          Service = "lambda.amazonaws.com",
        },
      },
    ],
  })
}

resource "aws_iam_role_policy_attachment" "lambda_execution_role_xml_into_s3_policy_1" {
  role       = aws_iam_role.lambda_execution_role_xml_into_s3.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonAPIGatewayInvokeFullAccess"
}

resource "aws_iam_role_policy_attachment" "lambda_execution_role_xml_into_s3_policy_2" {
  role       = aws_iam_role.lambda_execution_role_xml_into_s3.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonS3FullAccess"
}

resource "aws_iam_role_policy_attachment" "lambda_execution_role_xml_into_s3_policy_3" {
  role       = aws_iam_role.lambda_execution_role_xml_into_s3.name
  policy_arn = "arn:aws:iam::aws:policy/CloudWatchEventsFullAccess"
}

resource "aws_iam_role_policy_attachment" "lambda_execution_role_xml_into_s3_policy_4" {
  role       = aws_iam_role.lambda_execution_role_xml_into_s3.name
  policy_arn = "arn:aws:iam::aws:policy/AmazonSQSFullAccess"
}

resource "aws_iam_role_policy_attachment" "lambda_basic" {
  policy_arn = "arn:aws:iam::aws:policy/service-role/AWSLambdaBasicExecutionRole"
  role = aws_iam_role.lambda_execution_role_xml_into_s3.name
}

resource "aws_lambda_permission" "xml-into-s3-api" {
  depends_on    = [aws_apigatewayv2_api.xml-into-s3-api, aws_apigatewayv2_stage.xml-into-s3-api-stage]
  statement_id  = "AllowExecutionFromAPIGateway"
  action        = "lambda:InvokeFunction"
  function_name = aws_lambda_function.xml-into-s3.function_name
  principal     = "apigateway.amazonaws.com"

  source_arn = "${aws_apigatewayv2_api.xml-into-s3-api.execution_arn}/*/*"
}

////////////////////////////////////////////////

// Lambda Function - 2: XML to PDF
// This is the lambda function that takes the xml file, Converts it to PDF and stores it in s3.


resource "aws_lambda_function" "xml-into-pdf" {
  depends_on = [aws_sqs_queue.xml-into-pdf-queue]

  function_name = "xml-into-pdf"
  image_uri      = "${var.account_id}.dkr.ecr.eu-north-1.amazonaws.com/xml-into-pdf-repo:latest"
  package_type   = "Image" 
  role        = aws_iam_role.lambda_execution_role_xml_into_s3.arn
  publish     = true
  timeout     = 30
}

resource "aws_lambda_event_source_mapping" "lambda_test_sqs_trigger" {
  event_source_arn = aws_sqs_queue.xml-into-pdf-queue.arn
  function_name    = aws_lambda_function.xml-into-pdf.arn
  depends_on       = [aws_sqs_queue.xml-into-pdf-queue]
}


////////////////////////////////////////////////

// Lambda Function - 3: Backend lambda function
// This is the lambda function that takes of the the backend request and responses from admin and banks.



/////////////////////////////////////////////////





