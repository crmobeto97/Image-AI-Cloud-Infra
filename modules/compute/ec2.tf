data "aws_ami" "ubuntu" {
  most_recent = true
  # name_value_amd = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-amd64-server-*"]
  # name_value_arn = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-arm64-server-*"]
  filter {
    name   = "name"
    values = ["ubuntu/images/hvm-ssd/ubuntu-jammy-22.04-arm64-server-*"] #
  }

  filter {
    name   = "virtualization-type"
    values = ["hvm"]
  }

  owners = ["099720109477"] # Canonical
}

resource "aws_instance" "insatnces_1" {
  ami                       = data.aws_ami.ubuntu.id
  instance_type             = var.instance_type
  iam_instance_profile      = var.iam_instance_profile
  key_name                  = var.key_name
  
  root_block_device {
    volume_size = var.volume_size_1
    volume_type = "gp3"
    tags = merge(
        {
          Name = "${var.resource_prefix}-root-volume-1"
        },
        var.tags
    )
  }
  
  ## Network ##
  #availability_zone    = var.availability_zones[1]
  private_ip               = var.private_ip
  subnet_id                = element(var.public_subnet_ids, 0) # Example, select first subnet
  vpc_security_group_ids   = var.security_groups_ids
  
  # Internal config ##
  user_data                = var.user_data
  
  tags = merge(
    {
      Name = "${var.resource_prefix}-1"
    },
    var.tags
  )
  
}


resource "aws_instance" "insatnces_2" {
  ami                       = "ami-0345f44fe05216fc4"
  instance_type             = "m5a.xlarge"
  iam_instance_profile      = var.iam_instance_profile
  key_name                  = var.key_name
  
  root_block_device {
    volume_size = var.volume_size_1
    volume_type = "gp3"
    tags = merge(
        {
          Name = "${var.resource_prefix}-root-volume-2"
        },
        var.tags
    )
  }
  
  ## Network ##
  #availability_zone    = var.availability_zones[1]
  private_ip               = "10.0.0.6"
  subnet_id                = element(var.public_subnet_ids, 0) # Example, select first subnet
  vpc_security_group_ids   = var.security_groups_ids
  
  # Internal config ##
  # user_data                = var.user_data
  
  tags = merge(
    {
      Name = "${var.resource_prefix}-2"
    },
    var.tags
  )
  
}