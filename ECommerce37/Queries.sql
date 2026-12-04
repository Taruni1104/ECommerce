create database Ecommerce037;
use ecommerce037;
create table admindata(adminid binary(16) primary key, admin_username varchar(50) not null, admin_useremail varchar(50) unique key not null,
 admin_userpassword varbinary(255) not null, 
 admin_useraddress tinytext not null, admin_profile_image varchar(20), 
 admin_phone_no varchar(12), otp char(6),
 otp_expiry_time datetime,account_status enum('active','inactive'));
show tables;
desc admindata;
select * from admindata;
create table items(itemid binary(16) primary key, itemname varchar(255) not null, item_description longtext, item_about longtext, item_price decimal(20,4) not null, 
item_stock int unsigned default 1, item_imagename varchar(20) unique key not null, item_category enum('home_applications','fashion','toys','Electronics','sports'), 
added_by binary(16) not null, foreign key(added_by) references admindata(adminid) on update cascade on delete cascade);
select * from items;
create table userdata(userid binary(16) primary key, user_username varchar(50) not null, user_useremail varchar(50) unique key not null,
 user_userpassword varbinary(255) not null, 
 user_useraddress tinytext not null, user_profile_image varchar(20), 
 user_phone_no varchar(12), generateotp char(6),
 otp_expirytime datetime, accounts_status enum('active','inactive'));
 select * from userdata;
 drop table userdata;
 create table userdata (userid binary(16) primary key,username varchar(50) not null,useremail varchar(50) unique key not null,
 useraddress varchar(70) not null,userphone varchar(20) unique key,userpassword varbinary(255) not null,
 usergender enum('Male','Female','others'),otp char(6),otp_expiry_time datetime,account_status enum('inactive','active'));
 