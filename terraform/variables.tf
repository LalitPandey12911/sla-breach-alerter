variable "region" {
  type    = string
  default = "ap-south-1"
}

variable "project" {
  type    = string
  default = "sla-alerter"
}

variable "sender_email" {
  type = string
}

variable "assignee_email" {
  type = string
}

variable "manager_email" {
  type = string
}