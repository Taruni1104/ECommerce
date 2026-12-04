from flask import Flask,request,url_for,jsonify,session
from werkzeug.middleware.proxy_fix import ProxyFix
from flask_cors import CORS
from flask_session import Session
from cmail import send_mail
from otp import genotp
from datetime import datetime,timedelta
from flask_bcrypt import Bcrypt
from werkzeug.utils import secure_filename
import re
import os
import razorpay
client = razorpay.Client(auth=("rzp_test_U5774uxXsiueP9", "IsicPzPXchdOoZ32DZkMJHyu"))
from mysql.connector import (connection)
BASE_DIR=os.path.dirname(os.path.abspath(__file__))
print(BASE_DIR)
static_path=os.path.join(BASE_DIR,'static','uploads')
os.makedirs(static_path,exist_ok=True)
allowed_extensions={'jpg','jpeg','png','webp','gif'}
mydb=connection.MySQLConnection(user='root',host='localhost',password='admin@123',db='Ecommerce037')
app=Flask(__name__)
app.secret_key='Code@123'
app=Flask(__name__)
CORS(app,supports_credentials=True,origins=['http://localhost:5173'])
app.config['SESSION_TYPE'] = 'filesystem'
app.config["PERMANENT_SESSION_LIFETIME"]=timedelta(days=1)
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = "Lax"
app.config['SESSION_COOKIE_SECURE'] = False
app.config['UPLOAD_FLODER']=static_path
Session(app)
bcrypt=Bcrypt(app)
@app.route('/',methods=['GET'])
def home():
    return jsonify({"status":"success","message":"ok"}),200
@app.route('/admin/create',methods=['POST'])
def admincreate():
    cursor=None
    try:
        data=request.get_json() #dictinary data
        print(data)
        if not data:
            return jsonify({"status":"failed","message":"No input data given"}),401
        username=data.get('username').strip()
        if not username:
            return jsonify({"status":"failed","message":"username is required"}),401
        useremail=data.get('useremail').strip()
        if not useremail:
            return jsonify({"status":"failed","message":"Email required"}),401
        strg='^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        pattern=re.compile(strg,re.IGNORECASE)
        if not pattern.match(useremail):
            return jsonify({"status":"failed","message":"Invalid email"}),401
        userpassword=data.get('userpassword').strip()
        if not userpassword:
            return jsonify({"status":"failed","message":"password required"})
        hash_password=bcrypt.generate_password_hash(userpassword).decode('utf-8')
        useraddress=data.get('useraddress')
        if not useraddress:
            return jsonify({"status":"failed","message":"address required"})
        server_otp=genotp()
        otp_expiry_time=datetime.now()+timedelta(minutes=5)
        subject='Admin registration otp'
        body=f'use the given otp {server_otp}'
        send_mail(to=useremail,subject=subject,body=body)
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select adminid,account_status,otp_expiry_time from admindata where admin_useremail=%s',[useremail])
        admin_storeddata=cursor.fetchone()
        if admin_storeddata:
            if admin_storeddata[1]=='active':
                return jsonify({"status":"failed","message":"Useralready existed"})
            if admin_storeddata[1]=='inactive' and admin_storeddata[2]< datetime.now():
                cursor.execute('update admindata set admin_username=%s,admin_userpassword=%s,admin_useraddress=%s,otp=%s,otp_expiry_time=%s,account_status=%s where admin_useremail=%s',[username,hash_password,useraddress,server_otp,otp_expiry_time,'inactive',useremail])
            if admin_storeddata[1]=='inactive' and admin_storeddata[2]> datetime.now():
                return jsonify({"status":"success","message":"Pls verify otp"})
        else:
            cursor.execute('insert into admindata(adminid,admin_username,admin_useremail,admin_userpassword,admin_useraddress,otp,otp_expiry_time,account_status) values(uuid_to_bin(uuid()),%s,%s,%s,%s,%s,%s,%s)',[username,useremail,hash_password,useraddress,server_otp,otp_expiry_time,'inactive'])
        mydb.commit()
        return jsonify({"status":"success","useremail":useremail,"message":f"Otp has been sent to given mail"}),200
    except Exception as e:
        print('Error inadmin register',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"})
    finally:
        if cursor:
            cursor.close()

@app.route('/admin/otpverify',methods=['POST'])
def admin_otpverify():
    cursor=None
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"No input data was given"})
        user_otp=data.get('otp')
        user_otp_time=datetime.now()
        useremail=data.get('userEmail')
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select adminid,account_status,otp_expiry_time,otp from admindata where admin_useremail=%s',[useremail])
        admin_storeddata=cursor.fetchone()
        if admin_storeddata:
            if admin_storeddata[1]=='active':
                return jsonify({"status":"failed","message":"Useralready existed"})
            if admin_storeddata[1]=='inactive' and admin_storeddata[2]<user_otp_time:
                return jsonify({"status":"failed","message":"OTP Expiried"}),401
            if admin_storeddata[1]=='inactive' and admin_storeddata[2]>user_otp_time:
                if admin_storeddata[3]==user_otp:
                    cursor.execute('update admindata set otp=null,otp_expiry_time=null,account_status="active" where admin_useremail=%s',[useremail])
                    mydb.commit()
                    return jsonify({"status":"success","message":"otp verification successful"}),200
                else:
                    return jsonify({"status":"failure","message":"OTP invalid"}),404
        else:
            return jsonify({"status":"failed","message":"NO user found"})    
    except Exception as e:
        mydb.rollback()
        return jsonify({"status":"failed","message":f"Otp verification failed {str(e)}"}),500
    finally:
        if cursor:
            cursor.close()

@app.route('/admin/login',methods=['POST'])
def adminlogin():
    cursor=None
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"NO input data was given"}),400
        login_useremail=data.get('email')
        if not login_useremail:
            return jsonify({"status":"failed","message":"Email required"}),401
        login_userpassword=data.get("password")
        if not login_userpassword:
            return jsonify({"status":"failed","message":"password required"}),401
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select bin_to_uuid(adminid),account_status,admin_userpassword,admin_username from admindata where admin_useremail=%s',[login_useremail])
        admin_storeddata=cursor.fetchone() #(1,'inactive','hash')
        if not admin_storeddata:
            return jsonify({"status":"failed","message":"No account found"}),400
        if admin_storeddata[1]=='inactive':
            return  jsonify({"status":"failed","message":"User Not verified pls register"})
        if admin_storeddata[1]=='active':
            if bcrypt.check_password_hash(admin_storeddata[2],login_userpassword):
                session['adminid']=admin_storeddata[0]
                session['admin_username']=admin_storeddata[3]
                session['admin_email']=login_useremail
                print(session,'after login')
                return jsonify({"status":"success","message":"Login successful","admin":{"adminid":session.get('adminid'),"adminemail":session.get('admin_email'),"adminname":session.get('admin_username')}}),200
            else:
                return jsonify({"status":"failed","message":"Invalid password"}),400
    except Exception as e:
        print('Error in login',str(e))
        return jsonify({"status":"failed","message":"Login verification failed"}),500
    finally:
        if cursor:
            cursor.close()


#python fuctionality to check extensions of image filename
def allowed_filetype(filename:str)->bool:
    return '.' in filename and filename.rsplit('.',1)[-1].lower() in allowed_extensions
@app.route('/admin/additem',methods=['POST'])
def additem():
    if 'adminid' not in session:
        return jsonify({"status":"failed","message":"pls login first no session found"}),401
    cursor=None 
    image_path=None
    try:
        itemdata=request.form
        if not itemdata:
            return jsonify({"status":"failed","message":"no input data given"}),400
        item_name=itemdata.get('title') #'None'
        if not item_name:
            return jsonify({"status":"failed","message":"Item name required"}),400
        item_description=itemdata.get('Description')
        item_about=itemdata.get('About_item')
        item_price=itemdata.get('price') #'557.67' or'fivefiftyfive'
        if not item_price:
            return jsonify({"status":"failed","message":"Item price required"}),400
        item_quantity=itemdata.get('quantity')
        if not item_quantity:
            return jsonify({"status":"failed","message":"Item quantity required"}),400
        try:
            item_price=float(item_price)
            item_quantity=int(item_quantity)
        except ValueError:
            return jsonify({"status":"failed","message":"Invalid price or quantity type"}),422
        item_category=itemdata.get('category','home_appliences')
        item_filedata=request.files.get('file')
        print(item_filedata)
        if not item_filedata:
            jsonify({"status":"failed","message":"Image required"}),400
        if not item_filedata.mimetype.startswith('image/'):
            return jsonify({"status":"failed","message":"Invalid filedata pls give image file"}),400
        if not allowed_filetype(item_filedata.filename):
            return jsonify({"status":"failed","message":f"Invalid filetype pls give jpg,jpeg,png,webp,gif"}),422
        sec_file=secure_filename(item_filedata.filename)
        ext=os.path.splitext(sec_file)
        new_filename=genotp()+ext[1] #"G6nE5g.png"
        image_path=os.path.join(app.config['UPLOAD_FLODER'],new_filename)
        item_filedata.save(image_path)
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        added_by=session.get('adminid')
        cursor.execute('insert into items(itemid,itemname,item_description,item_about,item_price,item_stock,item_imagename,item_category,added_by) values(uuid_to_bin(uuid()),%s,%s,%s,%s,%s,%s,%s,uuid_to_bin(%s))',[item_name,item_description,item_about,item_price,item_quantity,new_filename,item_category,added_by])
        mydb.commit()
        return jsonify({"status":"success","message":"Item added successfully"}),200
    except Exception as e:
        print('Error in additem',str(e))
        mydb.rollback()
        # if os.path.exists(image_path):
        #     os.remove(image_path)
        #     return jsonify({"status":"failed","message":f"{str(e)}"}),500
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()

@app.route('/admin/items',methods=['GET'])
def adminitems():
    if not session.get('adminid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(itemid),itemname,item_description,item_about,item_price,item_stock,item_category,item_imagename from items where added_by=uuid_to_bin(%s)',[session.get('adminid')])
        admin_itemsdata=cursor.fetchall()
        print(admin_itemsdata)
        if not admin_itemsdata:
            return jsonify({"status":"failed","message":"No items added"}),400
        products=[]
        for item in admin_itemsdata:
            products.append({
                "itemid":item[0],
                "itemname":item[1][0:10],
                "item_desc":item[2],
                "item_about":item[3],
                "price":item[4],
                "quantity":item[5],
                "category":item[6],
                "image":url_for('static',filename=f'uploads/{item[7]}',_external=True)
            })
        return jsonify({"status":"success","message":"Admin products","products":products}),200
    except Exception as e:
        print('Error in adminproducts',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()


@app.route('/admin/items/<itemid>',methods=['GET'])
def itemview(itemid):
    if not session.get('adminid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(itemid),itemname,item_description,item_about,item_price,item_stock,item_category,item_imagename from items where added_by=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)',[session.get('adminid'),itemid])
        item_data=cursor.fetchone()
        print(item_data)
        if not item_data:
            return jsonify({"status":"failed","message":"No item found"}),400
     
        product={
            "itemid":item_data[0],
            "itemname":item_data[1][0:10],
            "item_desc":item_data[2],
            "item_about":item_data[3],
            "price":item_data[4],
            "quantity":item_data[5],
            "category":item_data[6],
            "image":url_for('static',filename=f'uploads/{item_data[7]}',_external=True)
            }
        return jsonify({"status":"success","message":"Admin products","product":product}),200
    except Exception as e:
        print('Error in adminproducts',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()


@app.route('/admin/delete/<itemid>',methods=['DELETE'])
def itemdelete(itemid):
    if not session.get('adminid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    old_image_path=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(itemid),itemname,item_description,item_about,item_price,item_stock,item_category,item_imagename from items where added_by=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)',[session.get('adminid'),itemid])
        item_data=cursor.fetchone()
        print(item_data)
        if not item_data:
            return jsonify({"status":"failed","message":"No item found"}),400
        item_imgname=item_data[7]
        old_image_path=os.path.join(app.config['UPLOAD_FLODER'],item_imgname)
        print(old_image_path)
        cursor.execute('delete from items where added_by=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)',[session.get('adminid'),itemid])
        mydb.commit()
        if old_image_path:
            os.remove(old_image_path)
        return jsonify({"status":"success","message":"Item Deleted Successfully"}),200
    except Exception as e:
        mydb.rollback()
        return jsonify({"status":"failed","message":f"Could not delete item {str(e)} "}),500
    finally:
        if cursor:
            cursor.close()



@app.route('/admin/update/<itemid>',methods=['PUT'])
def itemupdate(itemid):
    if not session.get('adminid'):
            return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    old_image_path=None
    new_image_path=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(itemid),itemname,item_description,item_about,item_price,item_stock,item_category,item_imagename from items where added_by=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)',[session.get('adminid'),itemid])
        item_data=cursor.fetchone()
        print(item_data)
        if not item_data:
            return jsonify({"status":"failed","message":"No item found"}),400
        old_image=item_data[7]
        #get all the updated details
        data=request.form
        if not data:
            return jsonify({"status":"failed","message":"No input was given"}),400
        updated_itemname=data.get('title').strip()
        updated_itemdesc=data.get('Description').strip()
        updated_itemabout=data.get('About_item').strip()
        updated_itemquantity=data.get('quantity')
        updated_itemprice=data.get('price')
        try:
            updated_itemprice=float(updated_itemprice)
            updated_itemquantity=int(updated_itemquantity)
        except ValueError:
            return jsonify({"status":"failed","message":"Invalid type for price or quantity"}),400
        updated_category=data.get('category')
        updated_filedata=request.files.get('file')
        print(updated_filedata)
        filename=item_data[7] #getting old image filename from DB
        if updated_filedata:
            filename=updated_filedata.filename
            if not updated_filedata.mimetype.startswith('image/'):
                return jsonify({"status":"failed","message":"Invalid filedata pls give image file"}),400
            if not allowed_filetype(filename):
                return jsonify({"status":"failed","message":f"Invalid filetype pls give jpg,jpeg,png,webp,gif"}),422
            sec_file=secure_filename(filename)
            ext=os.path.splitext(sec_file)
            filename=genotp()+ext[1] #"G6nE5g.png"
            new_image_path=os.path.join(app.config['UPLOAD_FLODER'],filename)
            updated_filedata.save(new_image_path)
            old_image_path=os.path.join(app.config['UPLOAD_FLODER'],old_image)
        cursor.execute("update items set itemname=%s,item_description=%s,item_about=%s,item_price=%s,item_stock=%s,item_imagename=%s,item_category=%s where added_by=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)",[updated_itemname,updated_itemdesc,updated_itemabout,updated_itemprice,updated_itemquantity,filename,updated_category,session.get('adminid'),itemid])
        mydb.commit()
        if old_image_path and os.path.exists(new_image_path):
            os.remove(old_image_path)
        return jsonify({"status":"success","message":"Item Updated successfully"}),200
    except Exception as e:
        mydb.rollback()
        return jsonify({"status":"failed","message":f"Could not update item {str(e)} "}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/user/create',methods=['POST'])
def usercreate():
    cursor=None
    try:
        data=request.get_json() #dictinary data
        print(data)
        if not data:
            return jsonify({"status":"failed","message":"No input data given"}),401
        username=data.get('username').strip()
        if not username:
            return jsonify({"status":"failed","message":"username is required"}),401
        useremail=data.get('useremail').strip()
        if not useremail:
            return jsonify({"status":"failed","message":"Email required"}),401
        strg='^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        pattern=re.compile(strg,re.IGNORECASE)
        if not pattern.match(useremail):
            return jsonify({"status":"failed","message":"Invalid email"}),401
        userpassword=data.get('userpassword').strip()
        if not userpassword:
            return jsonify({"status":"failed","message":"password required"})
        hash_password=bcrypt.generate_password_hash(userpassword).decode('utf-8')
        useraddress=data.get('useraddress')
        if not useraddress:
            return jsonify({"status":"failed","message":"address required"})
        userphone=data.get('userphone')
        usergender=data.get('usergender')
        server_otp=genotp()
        otp_expiry_time=datetime.now()+timedelta(minutes=5)
        subject='User registration otp'
        body=f'Use the given otp {server_otp}'
        send_mail(to=useremail,subject=subject,body=body)
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select userid,account_status,otp_expiry_time from userdata where useremail=%s',[useremail])
        user_storeddata=cursor.fetchone()
        print('user_storeddata',user_storeddata)
        if user_storeddata:
            if user_storeddata[1]=='active':
                return jsonify({"status":"failed","message":"Useralready existed"})
            if user_storeddata[1]=='inactive' and user_storeddata[2]< datetime.now():
                cursor.execute('update userdata set username=%s,userpassword=%s,useraddress=%s,otp=%s,otp_expiry_time=%s,account_status=%s where useremail=%s',[username,hash_password,useraddress,server_otp,otp_expiry_time,'inactive',useremail])
                mydb.commit()
            if user_storeddata[1]=='inactive' and user_storeddata[2]> datetime.now():
                return jsonify({"status":"success","message":"Pls verify otp"})
        else:
            cursor.execute('insert into userdata(userid,username,useremail,userpassword,useraddress,otp,otp_expiry_time,account_status,userphone,usergender) values(uuid_to_bin(uuid()),%s,%s,%s,%s,%s,%s,%s,%s,%s)',[username,useremail,hash_password,useraddress,server_otp,otp_expiry_time,'inactive',userphone,usergender])
            mydb.commit()
        return jsonify({"status":"success","useremail":useremail,"message":f"Otp has been sent to given mail"}),200
    except Exception as e:
        print('Error in user register',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"})
    finally:
        if cursor:
            cursor.close()
            mydb.close()

@app.route('/user/otpverify',methods=['POST'])
def user_otpverify():
    cursor=None
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"No input data was given"})
        user_otp=data.get('otp')
        user_otp_time=datetime.now()
        useremail=data.get('userEmail')
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select userid,account_status,otp_expiry_time,otp from userdata where useremail=%s',[useremail])
        user_storeddata=cursor.fetchone()
        if user_storeddata:
            if user_storeddata[1]=='active':
                return jsonify({"status":"failed","message":"Useralready existed"})
            if user_storeddata[1]=='inactive' and user_storeddata[2]<user_otp_time:
                return jsonify({"status":"failed","message":"OTP Expiried"}),401
            if user_storeddata[1]=='inactive' and user_storeddata[2]>user_otp_time:
                if user_storeddata[3]==user_otp:
                    cursor.execute('update userdata set otp=null,otp_expiry_time=null,account_status="active" where useremail=%s',[useremail])
                    mydb.commit()
                    return jsonify({"status":"success","message":"otp verification successful"}),200
                else:
                    return jsonify({"status":"failure","message":"OTP invalid"}),404
        else:
            return jsonify({"status":"failed","message":"NO user found"})    
    except Exception as e:
        mydb.rollback()
        return jsonify({"status":"failed","message":f"Otp verification failed {str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/user/login',methods=['POST'])
def userlogin():
    cursor=None
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"NO input data was given"}),400
        login_useremail=data.get('email')
        if not login_useremail:
            return jsonify({"status":"failed","message":"Email required"}),401
        login_userpassword=data.get("password")
        if not login_userpassword:
            return jsonify({"status":"failed","message":"password required"}),401
        mydb.ping(reconnect=True) #automatically restart mysql connection
        cursor=mydb.cursor()
        cursor.execute('select bin_to_uuid(userid),account_status,userpassword,username from userdata where useremail=%s',[login_useremail])
        user_storeddata=cursor.fetchone() #(1,'inactive','hash')
        if not user_storeddata:
            return jsonify({"status":"failed","message":"No account found"}),400
        if user_storeddata[1]=='inactive':
            return  jsonify({"status":"failed","message":"User Not verified pls register"})
        if user_storeddata[1]=='active':
            if bcrypt.check_password_hash(user_storeddata[2],login_userpassword):
                print(session,'before login')
                session['userid']=user_storeddata[0]
                session['username']=user_storeddata[3]
                session['user_email']=login_useremail
                print(session,'after login')
                return jsonify({"status":"success","message":"Login successful","user":{"userid":session.get('userid'),"useremail":session.get('user_email'),"username":session.get('username')}}),200
            else:
                return jsonify({"status":"failed","message":"Invalid password"}),400
    except Exception as e:
        print('Error in login',str(e))
        return jsonify({"status":"failed","message":"Login verification failed"}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/products',methods=['GET'])
def products():
    cursor=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(itemid),itemname,item_description,item_about,item_price,item_stock,item_category,item_imagename from items')
        itemsdata=cursor.fetchall()
        
        if not itemsdata:
            return jsonify({"status":"failed","message":"No items added"}),400
        products=[]
        for item in itemsdata:
            products.append({
                "itemid":item[0],
                "itemname":item[1][0:10],
                "item_desc":item[2],
                "item_about":item[3],
                "price":item[4],
                "quantity":item[5],
                "category":item[6],
                "image":url_for('static',filename=f'uploads/{item[7]}',_external=True)
            })
        return jsonify({"status":"success","message":"products","products":products}),200
    except Exception as e:
        print('Error in products',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/user/cart',methods=['POST'])
def addcart():
    if not session.get('userid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"No input given"}),401
        itemid=data.get('itemid')
        quantity=data.get('quantity')
        try:
            quantity=int(quantity)
        except ValueError:
            return jsonify({"status":"failed","message":"Invalid type for quantity"}),400
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select item_stock from items where itemid=uuid_to_bin(%s)',[itemid])
        item_data=cursor.fetchone()
        if not item_data:
            return jsonify({"status":"failed","message":"Item Not found"}),404
        available_stock=item_data[0] #5
        if quantity>available_stock:
            return jsonify({"status":"failed","message":"quantity exceeded than available stock"}),400
        #checking product already in cart or not
        cursor.execute('select quantity from cart where itemid=uuid_to_bin(%s) and userid=uuid_to_bin(%s)',[itemid,session.get('userid')])
        cart_quantity=cursor.fetchone()
        if cart_quantity:
            updated_quantity=cart_quantity[0]+1
            if updated_quantity>available_stock:
                return jsonify({"status":"failed","message":"Item quantity exceed than available stock"}),401
            cursor.execute('update cart set quantity=%s where userid=uuid_to_bin(%s) and itemid=uuid_to_bin(%s)',[updated_quantity,session.get('userid'),itemid])
            message="Item quantity updated in Cart"
            mydb.commit()
        else:
            cursor.execute('insert into cart(cart_id,itemid,userid,quantity) values(uuid_to_bin(uuid()),uuid_to_bin(%s),uuid_to_bin(%s),%s)',[itemid,session.get('userid'),quantity])
            message='Item Added to cart'
            mydb.commit()
        return jsonify({"status":"success","message":message}),200
    except Exception as e:
        mydb.rollback()
        print('Error in cart',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/user/cart/view',methods=['GET'])
def viewcart():
    if not session.get('userid'):
            return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select bin_to_uuid(i.itemid),i.itemname,i.item_price,c.quantity,i.item_category,i.item_imagename from items i inner join cart c on i.itemid=c.itemid where c.userid=uuid_to_bin(%s)',[session.get('userid')])
        cart_items=cursor.fetchall()
        print(cart_items)
        if not cart_items:
            return jsonify({"status":"failed","message":"No cart items"}),401
        items_data=[]
        sub_total=0
        for item in cart_items:
            itemid=item[0]
            itemname=item[1]
            price=float(item[2])
            quantity=int(item[3])
            category=item[4]
            image_url=url_for('static',filename=f'uploads/{item[5]}',_external=True)
            total=price *quantity #200 400
            sub_total=sub_total+total
            items_data.append({
                "itemid":itemid,
                "itemname":itemname,
                "price":price,
                "quantity":quantity,
                "total":total,
                "category":category,
                "image":image_url,
                "sub_total":sub_total
            })
        delivery=40
        tax=round(sub_total*0.05,2)
        grand_total=delivery+tax+sub_total
        return jsonify({"status":"success","message":"cart_items","cart_items":items_data,
                        "summary":{"delivery":delivery,"tax":tax,"grand_total":grand_total,"subtotal":sub_total}}),200
    except Exception as e:
        print('Error in cart',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()

@app.route('/user/cart/update',methods=['PUT'])
def cartupdate():
    if not session.get('userid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"No input given"}),401
        itemid=data.get('itemid')
        quantity=data.get('quantity')
        try:
            quantity=int(quantity)
        except ValueError:
            return jsonify({"status":"failed","message":"Invalid type for quantity"}),400
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select item_stock from items where itemid=uuid_to_bin(%s)',[itemid])
        item_data=cursor.fetchone()
        if not item_data:
            return jsonify({"status":"failed","message":"Item Not found"}),404
        available_stock=item_data[0] #5
        if quantity>available_stock:
            return jsonify({"status":"failed","message":"quantity exceeded than available stock"}),400
        #checking product already in cart or not
        cursor.execute('select quantity from cart where itemid=uuid_to_bin(%s) and userid=uuid_to_bin(%s)',[itemid,session.get('userid')])
        cart_quantity=cursor.fetchone()
        if not cart_quantity:
            return  jsonify({"status":"failed","message":"No Item found in cart"}),400
        cursor.execute('update cart set quantity=%s where itemid=uuid_to_bin(%s) and userid=uuid_to_bin(%s)',[quantity,itemid,session.get('userid')])
        message='cart item updated successfully'
        mydb.commit()
        return jsonify({"ststus":"success","message":message}),200
    except Exception as e:
        mydb.rollback()
        print('Error in cart',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
@app.route('/user/cart/remove/<itemid>',methods=['DELETE'])
def cartremove(itemid):
    if not session.get('userid'):
        return jsonify({"status":"failed","message":"No session found pls login"}),401
    try:
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        cursor.execute('select item_stock from items where itemid=uuid_to_bin(%s)',[itemid])
        item_data=cursor.fetchone()
        if not item_data:
            return jsonify({"status":"failed","message":"Item Not found"}),404
        #checking product already in cart or not
        cursor.execute('select quantity from cart where itemid=uuid_to_bin(%s) and userid=uuid_to_bin(%s)',[itemid,session.get('userid')])
        cart_quantity=cursor.fetchone()
        if not cart_quantity:
            return  jsonify({"status":"failed","message":"No Item found in cart"}),400
        cursor.execute('delete from cart where itemid=uuid_to_bin(%s) and userid=uuid_to_bin(%s)',[itemid,session.get('userid')])
        message='cart item removed successfully'
        mydb.commit()
        return jsonify({"ststus":"success","message":message}),200
    except Exception as e:
        mydb.rollback()
        print('Error in cart',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()

@app.route('/payment',methods=['POST'])
def payment():
    if not session.get('userid'):
            return jsonify({"status":"failed","message":"No session found pls login"}),401
    cursor=None
    try:
        data=request.get_json()
        if not data:
            return jsonify({"status":"failed","message":"No input was given"}),401
        payment_type=data.get('type')
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        if payment_type=='cart':
            cursor.execute('select bin_to_uuid(i.itemid),i.itemname,i.item_price,c.quantity,i.item_category,i.item_imagename from items i inner join cart c on i.itemid=c.itemid where c.userid=uuid_to_bin(%s)',[session.get('userid')])
            cart_items=cursor.fetchall()
        else:
            itemid=data.get('itemid')
            quantity=data.get('quantity')
            cursor.execute('select item_stock from items where itemid=uuid_to_bin(%s)',[itemid])
            item_data=cursor.fetchone()
            if not item_data:
                return jsonify({"status":"failed","message":"Item Not found"}),404
            available_stock=item_data[0] #5
            if quantity>available_stock:
                return jsonify({"status":"failed","message":"quantity exceeded than available stock"}),400
            cursor.execute('select bin_to_uuid(i.itemid),i.itemname,i.item_price,i.item_stock,i.item_category,i.item_imagename from items i where itemid=uuid_to_bin(%s)',[itemid])
            storeditem_data=cursor.fetchone()
            cart_items=[(storeditem_data[0],storeditem_data[1],storeditem_data[2],quantity,storeditem_data[4],storeditem_data[5])]
        if not cart_items:
            return jsonify({"status":"failed","message":"No items"}),400
        items_data=[]
        sub_total=0
        for item in cart_items:
            itemid=item[0]
            itemname=item[1]
            price=float(item[2])
            quantity=int(item[3])
            category=item[4]
            image_url=url_for('static',filename=f'uploads/{item[5]}',_external=True)
            total=price *quantity #200 400
            sub_total=sub_total+total
            items_data.append({
                    "itemid":itemid,
                    "itemname":itemname,
                    "price":price,
                    "quantity":quantity,
                    "total":total,
                    "category":category,
                    "image":image_url,
                    "sub_total":sub_total
                })
        delivery=40
        tax=round(sub_total*0.05,2)
        grand_total=delivery+tax+sub_total
        razorpay_amount=int(grand_total*100) #convert into paise
        order=client.order.create({
            "amount": razorpay_amount,
            "currency": "INR",
            "receipt": f"{session.get('username')}"  
            })
        print('order created',order)
        return jsonify({
            "status":"success","order":{"order_id":order['id'],"amount":order['amount'],"currency":order['currency']},
            "cart_items":items_data,
            "summary":{"delivery":delivery,"tax":tax,"grand_total":grand_total,"subtotal":sub_total},'razorpay_key':'rzp_test_U5774uxXsiueP9'
        })
    except Exception as e:
        mydb.rollback()
        print('Error in order create',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
            mydb.close()

@app.route('/payment/verify',methods=['POST'])
def paymentverify():
    cursor=None
    try:
        if not session.get('userid'):
            return jsonify({"status":"failed","message":"pls login first"}),401
        data=request.get_json()
        razorpay_orderid=data.get('razorpay_order_id')
        razorpay_paymentid=data.get('razorpay_payment_id')
        razorpay_signature=data.get('razorpay_signature')
        payment_type=data.get('mode')
        params_dict={
            "razorpay_order_id":razorpay_orderid,
            'razorpay_payment_id':razorpay_paymentid,
            "razorpay_signature":razorpay_signature
        }
        try:
            client.utility.verify_payment_signature(params_dict)
            print("Signature verified successfully")
        except razorpay.errors.SignatureVerificationError:
            print("Signature verification failed")
            return jsonify({"status":"failed","message":"Verification failed"}),500
        mydb.ping(reconnect=True)
        cursor=mydb.cursor(buffered=True)
        if payment_type=='cart':
            cursor.execute('select bin_to_uuid(i.itemid),i.itemname,i.item_price,c.quantity,i.item_category,i.item_imagename from items i inner join cart c on i.itemid=c.itemid where c.userid=uuid_to_bin(%s)',[session.get('userid')])
            cart_items=cursor.fetchall()
        else:
            itemid=data.get('itemid')
            quantity=data.get('quantity')
            cursor.execute('select item_stock from items where itemid=uuid_to_bin(%s)',[itemid])
            item_data=cursor.fetchone()
            if not item_data:
                return jsonify({"status":"failed","message":"Item Not found"}),404
            available_stock=item_data[0] #5
            if quantity>available_stock:
                return jsonify({"status":"failed","message":"quantity exceeded than available stock"}),400
            cursor.execute('select bin_to_uuid(i.itemid),i.itemname,i.item_price,i.item_stock,i.item_category,i.item_imagename from items i where itemid=uuid_to_bin(%s)',[itemid])
            storeditem_data=cursor.fetchone()
            cart_items=[(storeditem_data[0],storeditem_data[1],storeditem_data[2],quantity,storeditem_data[4],storeditem_data[5])]
        if not cart_items:
            return jsonify({"status":"failed","message":"No items"}),400
        order_items=[]
        sub_total=0
        for item in cart_items:
            price=float(item[2])
            quantity=int(item[3])        
            total=price *quantity #200 400
            sub_total=sub_total+total
        delivery=40
        tax=round(sub_total*0.05,2)
        grand_total=delivery+tax+sub_total
        
        cursor.execute('insert into orders(razorpay_ordid, razorpay_payment_id,grand_total,delivery,tax,userid,sub_total) values(%s,%s,%s,%s,%s,uuid_to_bin(%s),%s)',[razorpay_orderid,razorpay_paymentid, grand_total,delivery,tax,session.get('userid'),sub_total])
        ord_id=cursor.lastrowid
        inserting_orditems='''insert into order_items(orderid,itemid,itemname,itemprice,itemquantity,itemcategory,itemimage,total) values(%s,uuid_to_bin(%s),%s,%s,%s,%s,%s,%s)'''
        for item in cart_items:
            itemid=item[0]
            itemname=item[1]
            price=float(item[2])
            quantity=int(item[3])
            category=item[4]
            image=item[5]
            image_url=url_for('static',filename=f'uploads/{item[5]}',_external=True)
            total=price *quantity #200 400
            sub_total=sub_total+total
            order_items.append({
                "itemid":itemid,
                "itemname":itemname,
                "price":price,
                "quantity":quantity,
                "total":total,
                "category":category,
                "image":image_url,
                "sub_total":sub_total
            })
            cursor.execute(inserting_orditems,[ord_id,itemid,itemname,price,quantity,category,image,total])
            #quantity update
            cursor.execute('update items set item_stock=item_stock-%s where itemid=uuid_to_bin(%s)',[quantity,itemid])
            mydb.commit()
        #deleting items from cart after payment
        cursor.execute('delete from cart where userid=uuid_to_bin(%s)',[session.get('userid')])
        mydb.commit()
        return jsonify({
            "status":"success",
            "message":"payment verification successfull",
            "ordered_items":order_items,
            "payment":{"payment_id":razorpay_paymentid,"order_id":razorpay_orderid},
            "summary":{"delivery":delivery,"tax":tax,"grand_total":grand_total,"subtotal":sub_total}
        })
    except Exception as e:
        mydb.rollback()
        print('Error in payment verification',str(e))
        return jsonify({"status":"failed","message":f"{str(e)}"}),500
    finally:
        if cursor:
            cursor.close()
            mydb.close()

@app.route('/user/logout',methods=['GET'])
def userlogout():
    session.clear()
    return jsonify({"status":"success","message":"user logout successfull"})

if __name__=="__main__":
    app.run()