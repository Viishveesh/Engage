resource "aws_lb_target_group" "engage_tg" {
  name     = "engage-tg"
  port     = 80
  protocol = "HTTP"
  vpc_id   = var.vpc_id

  health_check {
    path                = "/"
    protocol            = "HTTP"
    matcher             = "200"
    interval            = 30
    timeout             = 5
    healthy_threshold   = 2
    unhealthy_threshold = 2
  }
}

resource "aws_lb" "engage_alb" {
  name               = "engage-alb"
  internal           = false
  load_balancer_type = "application"
  security_groups    = [var.public_sg]
  subnets            = var.public_subnet_ids

  tags = {
    Name = "engage-ALB"
  }
}

resource "aws_lb_listener" "engage_listener" {
  load_balancer_arn = aws_lb.engage_alb.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.engage_tg.arn
  }
}

resource "aws_lb_target_group_attachment" "engage_ec2_attachment" {
  target_group_arn = aws_lb_target_group.engage_tg.arn
  target_id        = var.ec2_instance_id
  port             = 80
}