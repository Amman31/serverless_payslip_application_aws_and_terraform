// API gateway - 1: XML into S3 api
// This api takes XML files from employer and sends it to the lambda function

resource "aws_apigatewayv2_api" "xml-into-s3-api" {
  name          = "xml-into-s3-api"
  description   = "This api takes XML file and sends it to interim s3."
  protocol_type = "HTTP"
}

resource "aws_apigatewayv2_integration" "xml-into-s3-api-integration" {
  depends_on = [aws_lambda_function.xml-into-s3]
  api_id                   = aws_apigatewayv2_api.xml-into-s3-api.id
  integration_type         = "AWS_PROXY"
  integration_method       = "POST" 
  integration_uri          = aws_lambda_function.xml-into-s3.invoke_arn
  passthrough_behavior     = "WHEN_NO_MATCH"
  connection_type          = "INTERNET"
}

resource "aws_apigatewayv2_route" "xml-into-s3-api-route" {
  depends_on = [aws_apigatewayv2_integration.xml-into-s3-api-integration]

  api_id    = aws_apigatewayv2_api.xml-into-s3-api.id
  route_key = "POST /xml-into-s3/{isvSecretAPIKey}"
  target    = "integrations/${aws_apigatewayv2_integration.xml-into-s3-api-integration.id}"
}

resource "aws_apigatewayv2_stage" "xml-into-s3-api-stage" {
  depends_on = [aws_apigatewayv2_route.xml-into-s3-api-route]

  api_id    = aws_apigatewayv2_api.xml-into-s3-api.id
  name      = "default"
  auto_deploy = true
}

////////////////////////////////////////////////////////

