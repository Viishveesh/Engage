resource "aws_launch_template" "engage_lt" {
  name_prefix   = "engage-lt-"
  image_id      = var.ami_id
  instance_type = var.instance_type
  key_name      = var.key_name

  network_interfaces {
    associate_public_ip_address = true
    security_groups  = [var.security_group_id]
  }

  lifecycle {
    create_before_destroy = true
  }

  iam_instance_profile {
    name = "LabInstanceProfile"
  }

  tag_specifications {
    resource_type = "instance"
    tags = {
      Name = "engage-asg-instance"
    }
  }
}

resource "aws_autoscaling_group" "engage_asg" {
  desired_capacity     = var.desired_capacity
  min_size             = var.min_size
  max_size             = var.max_size
  vpc_zone_identifier  = var.public_subnet_ids
  target_group_arns    = [var.tg_arn]
  health_check_type    = "EC2"

  launch_template {
    id      = aws_launch_template.engage_lt.id
    version = "$Latest"
  }

  tag {
    key  = "Name"
    value = "qaw01-stas-asg.engage.live"
    propagate_at_launch = true
  }

}