resource "aws_sns_topic" "alert_topic" {
  name = "engage-http-cpu-alert"
}

resource "aws_sns_topic_subscription" "email_alert" {
  topic_arn = aws_sns_topic.alert_topic.arn
  protocol  = "email"
  endpoint  = "vs548739@dal.ca"
}