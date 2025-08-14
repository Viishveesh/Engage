module "vpc" {
    source = "./vpc"
}

module "ec2" {
    source = "./ec2"
    ec2-subnet = module.vpc.public_subnet
    ec2-public-sg = module.vpc.public_security_group
    ec2-private-sg = module.vpc.private_security_group
    ec2-pvt-sub = module.vpc.private_subnet
}

module "s3" {
    source = "./s3"
}

module "dynamodb" {
    source = "./dynamodb"
}



module "alb"{
    source = "./alb"
    vpc_id = module.vpc.vpc_id
    public_sg = module.vpc.public_security_group
    public_subnet_ids = [module.vpc.public_subnet, module.vpc.public_subnet_b]
    ec2_instance_id = module.ec2.ec2_instance_id
}

module "asg" {
    source = "./asg"
    tg_arn = module.alb.target_group_arn
    security_group_id = module.vpc.public_security_group
    public_subnet_ids = [module.vpc.public_subnet, module.vpc.public_subnet_b]
}

module "sns" {
    source = "./sns"
}

module "nat" {
    source = "./nat"
    pub_sub_id = module.vpc.public_subnet
    vpc_id = module.vpc.vpc_id
    private_sub_id = module.vpc.private_subnet
    private_sub_id_b = module.vpc.private_subnet_b
}