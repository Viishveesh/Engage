# Create EIP
resource "aws_eip" "nat_eip" {
#   vpc = true
}

# Create NAT Gateway
resource "aws_nat_gateway" "nat" {
  allocation_id = aws_eip.nat_eip.id
  subnet_id     = var.pub_sub_id
}

# Route table for private subnet
resource "aws_route_table" "private_rt" {
  vpc_id = var.vpc_id

  route {
    cidr_block     = "0.0.0.0/0"
    nat_gateway_id = aws_nat_gateway.nat.id
  }
}

# Associate it with private subnets
resource "aws_route_table_association" "private_a" {
  subnet_id      = var.private_sub_id
  route_table_id = aws_route_table.private_rt.id
}

resource "aws_route_table_association" "private_b" {
  subnet_id      = var.private_sub_id_b
  route_table_id = aws_route_table.private_rt.id
}