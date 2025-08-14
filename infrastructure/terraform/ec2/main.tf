resource "aws_instance" "server"{
    ami = "ami-00a929b66ed6e0de6"
    instance_type = "t2.micro"
    subnet_id = var.ec2-subnet
    vpc_security_group_ids = [var.ec2-public-sg]
    key_name = "dev-common"
    iam_instance_profile = "LabInstanceProfile"

    tags = {
        Name = "qaw01-e1.engage.live"
    }
}

resource "aws_instance" "private_server"{
    ami = "ami-00a929b66ed6e0de6"
    instance_type = "t2.micro"
    subnet_id = var.ec2-pvt-sub
    vpc_security_group_ids = [var.ec2-public-sg]
    key_name = "dev-common"
    iam_instance_profile = "LabInstanceProfile"
    associate_public_ip_address = false

    tags = {
        Name = "qaw01-e2.engage.live"
    }
}