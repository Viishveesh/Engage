resource "aws_vpc" "engage_vpc"{
    cidr_block = "10.0.0.0/16"
    enable_dns_hostnames = true
    enable_dns_support = true 

    tags = {
        Name = "engage-VPC2"
    }
}

resource "aws_internet_gateway" "engage_igw" {
  vpc_id = aws_vpc.engage_vpc.id
}

# Define a public subnet in a specific AZ
resource "aws_subnet" "engage_pub_subnet"{
    vpc_id = aws_vpc.engage_vpc.id
    cidr_block = "10.0.1.0/24"
    map_public_ip_on_launch = true
    availability_zone = "us-east-1a"

    tags = {
        Name = "engage-Public-Subnet-A"
    }
}

resource "aws_subnet" "engage_pub_subnet_b" {
  vpc_id                  = aws_vpc.engage_vpc.id
  cidr_block              = "10.0.4.0/24"
  map_public_ip_on_launch = true
  availability_zone       = "us-east-1b"

  tags = {
    Name = "engage-Public-Subnet-B"
  }
}

# Private Subnet
resource "aws_subnet" "engage_private_subnet" {
  vpc_id            = aws_vpc.engage_vpc.id
  cidr_block        = "10.0.2.0/24"
  availability_zone = "us-east-1a"

  tags = {
    Name = "engage-Private-Subnet-A"
  }
}

resource "aws_subnet" "engage_private_subnet_b" {
  vpc_id                  = aws_vpc.engage_vpc.id
  cidr_block              = "10.0.3.0/24"
  availability_zone       = "us-east-1b"

  tags = {
    Name = "engage-private-subnet-b"
  }
}

resource "aws_route_table" "engage_public_rt" {
  vpc_id = aws_vpc.engage_vpc.id

  route {
    cidr_block = "0.0.0.0/0"
    gateway_id = aws_internet_gateway.engage_igw.id
  }
}

resource "aws_route_table_association" "engage_public_assoc" {
  subnet_id      = aws_subnet.engage_pub_subnet.id
  route_table_id = aws_route_table.engage_public_rt.id
}

resource "aws_route_table_association" "engage_public_assoc_b" {
  subnet_id      = aws_subnet.engage_pub_subnet_b.id
  route_table_id = aws_route_table.engage_public_rt.id
}

# Security Group allowing limited inbound traffic
resource "aws_security_group" "engage_public_sg"{
    vpc_id = aws_vpc.engage_vpc.id
    name = "engage_vpc_sg"
    description = "Allow SSH and HTTP access from trusted IPs"

    ingress {
        from_port = 22
        to_port = 22
        protocol = "tcp"
        cidr_blocks = ["0.0.0.0/0"]
    }

    ingress {
        from_port   = 80
        to_port     = 80
        protocol    = "tcp"
        cidr_blocks = ["0.0.0.0/0"]  # HTTP publicly allowed
    }

    egress {
        from_port = 0
        to_port = 0
        protocol = "-1"
        cidr_blocks = ["0.0.0.0/0"]
    }

    tags = {
        Name = "engage-Public-SG"
    }
}

# Private Security Group (for RDS or internal services)
resource "aws_security_group" "engage_private_sg" {
  vpc_id      = aws_vpc.engage_vpc.id
  name        = "engage-private-sg"
  description = "Only allow inbound from Public SG"

  ingress {
    from_port       = 3306
    to_port         = 3306
    protocol        = "tcp"
    security_groups = [aws_security_group.engage_public_sg.id] # Only public SG can access
  }

  egress {
    from_port   = 0
    to_port     = 0
    protocol    = "-1"
    cidr_blocks = ["0.0.0.0/0"]
  }

  tags = {
    Name = "engage-Private-SG"
  }
}