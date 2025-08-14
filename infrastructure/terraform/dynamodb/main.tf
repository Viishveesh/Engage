resource "aws_dynamodb_table" "terraform-lock" {
    name           = "terraform_state"
    read_capacity  = 5
    write_capacity = 5
    hash_key       = "LockID"
    attribute {
        name = "LockID"
        type = "S"
    }
    tags = {
        "Name" = "DynamoDB Terraform State Lock Table"
    }
}

resource "aws_dynamodb_table" "users" {
  name         = "UsersTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"

  attribute {
    name = "email"
    type = "S"
  }

  tags = {
    Name = "Users Table"
  }
}

resource "aws_dynamodb_table" "courses" {
  name         = "CoursesTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "code" # unique course code like "ATC-FALL-2025"

  attribute {
    name = "code"
    type = "S"
  }

  tags = {
    Name = "Courses Table"
  }
}

resource "aws_dynamodb_table" "enrollments" {
  name         = "EnrollmentsTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "email"
  range_key    = "courseCode"

  attribute {
    name = "email"
    type = "S"
  }

  attribute {
    name = "courseCode"
    type = "S"
  }

  global_secondary_index {
    name            = "courseCode-index"
    hash_key        = "courseCode"
    projection_type = "ALL"
  }

  tags = {
    Name = "Enrollments Table"
  }
}


resource "aws_dynamodb_table" "sessions" {
  name         = "SessionsTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sessionId"

  attribute {
    name = "sessionId"
    type = "S"
  }

  tags = {
    Name = "Sessions Table"
  }
}

resource "aws_dynamodb_table" "hand_raises" {
  name         = "HandRaisesTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sessionId"
  range_key    = "email"

  attribute {
    name = "sessionId"
    type = "S"
  }

  attribute {
    name = "email"
    type = "S"
  }

  tags = {
    Name = "Hand Raises Table"
  }
}

resource "aws_dynamodb_table" "selected_speakers" {
  name         = "SelectedSpeakersTable"
  billing_mode = "PAY_PER_REQUEST"
  hash_key     = "sessionId"
  range_key    = "email"

  attribute {
    name = "sessionId"
    type = "S"
  }

  attribute {
    name = "email"
    type = "S"
  }

  tags = {
    Name = "Selected Speakers Table"
  }
}
