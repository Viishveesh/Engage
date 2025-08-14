variable "ami_id"{
    type = string
    default = "ami-00a929b66ed6e0de6"
}

variable "instance_type" {
    type = string
    default = "t2.micro"
}

variable "key_name" {
    type = string
    default = "dev-common"
}

variable "security_group_id"{
    type = string
}

variable "desired_capacity"{
    default = 1
}

variable "min_size"{
    default = 1
}

variable "max_size"{
    default = 2
}

variable "public_subnet_ids"{
    
}

variable "tg_arn"{
    
}