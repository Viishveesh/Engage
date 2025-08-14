output "asg_name" {
  value = aws_autoscaling_group.engage_asg.name
}

output "launch_template_id" {
  value = aws_launch_template.engage_lt.id
}