output "public_subnet" {
    value = aws_subnet.engage_pub_subnet.id
}

output "private_subnet" {
    value = aws_subnet.engage_private_subnet.id
}

output "private_subnet_b" {
    value = aws_subnet.engage_private_subnet_b.id
}

output "private_subnet_name"{
    value = aws_subnet.engage_private_subnet.tags["Name"]
}

output "public_security_group" {
    value = aws_security_group.engage_public_sg.id
}

output "private_security_group" {
    value = aws_security_group.engage_private_sg.id
}

output "vpc_id" {
    value = aws_vpc.engage_vpc.id
}

output "public_subnet_b" {
  value = aws_subnet.engage_pub_subnet_b.id
}