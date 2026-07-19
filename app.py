from flask import Flask,render_template,request,redirect,session
from datetime import datetime
import psycopg2

app=Flask(__name__)

app.secret_key="secret"

conn=psycopg2.connect(
host="localhost",
database="SMGRP",
user="postgres",
password="soham",
port="5433"
)

cursor=conn.cursor()


@app.route("/")
@app.route("/index")
def index_page():

    return render_template(
    "index.html"
    )


@app.route(
"/login",
methods=["GET","POST"]
)
def login_page():

    if request.method=="POST":

        username=request.form["username"]

        password=request.form["password"]

        query="""

        SELECT *

        FROM user_detail

        WHERE username=%s

        AND user_password=%s

        """

        cursor.execute(
        query,
        (
        username,
        password
        )
        )

        user=cursor.fetchone()

        if user:

            session["user"]=username

            if len(user)>=5:

                session["role"]=user[4]

            else:

                session["role"]="Admin"

            return redirect("/dashboard")

        else:

            return "Invalid Credentials"

    return render_template(
    "login.html"
    )


@app.route("/logout")
def logout():

    session.clear()

    return redirect(
    "/login"
    )


@app.route("/dashboard")
def dashboard():

    if "user" not in session:

        return redirect("/login")

    month=datetime.now().month
    year=datetime.now().year

    cursor.execute(
    """
    SELECT
    COALESCE(
    SUM(AMOUNT_PAID),
    0
    )
    FROM MAINTENANCE_PAID
    WHERE
    EXTRACT(MONTH FROM PAID_DATE)=%s
    AND
    EXTRACT(YEAR FROM PAID_DATE)=%s
    """,
    (
    month,
    year
    )
    )

    collection=cursor.fetchone()[0]

    cursor.execute(
    """
    SELECT
    COALESCE(
    SUM(PAID_AMOUNT),
    0
    )
    FROM EXPENSES
    WHERE
    EXTRACT(MONTH FROM PAID_DATE)=%s
    AND
    EXTRACT(YEAR FROM PAID_DATE)=%s
    """,
    (
    month,
    year
    )
    )

    expenses=cursor.fetchone()[0]

    balance=collection-expenses

    cursor.execute(
    """
    SELECT
    COUNT(*)
    FROM FLAT
    """
    )

    pending=cursor.fetchone()[0]

    cursor.execute(
    """
    SELECT activity
    FROM
    (
        SELECT
        PAID_DATE AS activity_date,
        CONCAT('Flat ',FID,' paid maintenance of ₹',AMOUNT_PAID) AS activity
        FROM MAINTENANCE_PAID

        UNION ALL

        SELECT
        PAID_DATE,
        CONCAT('Expense Added : ',REMARK,' (₹',PAID_AMOUNT,')')
        FROM EXPENSES
    ) A

    ORDER BY activity_date DESC

    LIMIT 5
    """
    )

    activities=cursor.fetchall()

    return render_template(
    "dashboard.html",
    collection=collection,
    expenses=expenses,
    balance=balance,
    pending=pending,
    activities=activities
    )

@app.route("/add_flat",methods=["GET","POST"])
def add_flat():

    if "user" not in session:

        return redirect("/login")

    if request.method=="POST":

        try:

            fid=request.form["fid"]
            floor=request.form["floor"]
            flat_type=request.form["flat_type"]
            wing=request.form["wing"]
            area=request.form["area"]

            query="""
            INSERT INTO FLAT
            (
            FID,
            FLAT_FLOOR,
            FLAT_TYPE,
            WING,
            CARPET_AREA
            )
            VALUES
            (
            %s,
            %s,
            %s,
            %s,
            %s
            )
            """

            cursor.execute(
            query,
            (
            fid,
            floor,
            flat_type,
            wing,
            area
            )
            )

            conn.commit()

            return redirect("/view_flats")

        except Exception as e:

            conn.rollback()

            return str(e)

    return render_template(
    "add_flat.html"
    )


@app.route("/view_flats")
def view_flats():

    if "user" not in session:

        return redirect("/login")

    cursor.execute(
    """
    SELECT *
    FROM FLAT
    ORDER BY FID
    """
    )

    flats=cursor.fetchall()

    return render_template(
    "view_flats.html",
    flats=flats
    )

@app.route("/Maintenance_record",methods=["GET","POST"])
def maintenance():

    if "user" not in session:

        return redirect("/login")

    cursor.execute("""
    SELECT FID
    FROM FLAT
    ORDER BY FID
    """)

    flats=cursor.fetchall()

    if request.method=="POST":

        try:

            fid=request.form["fid"]
            amount=request.form["amount"]
            payment_mode=request.form["payment_mode"]
            paid_date=request.form["paid_date"]

            query="""
            INSERT INTO MAINTENANCE_PAID
            (
            FID,
            PAYMENT_MODE,
            PAID_DATE,
            AMOUNT_PAID
            )
            VALUES
            (
            %s,
            %s,
            %s,
            %s
            )
            """

            cursor.execute(
            query,
            (
            fid,
            payment_mode,
            paid_date,
            amount
            )
            )

            conn.commit()

            return redirect("/dashboard")

        except Exception as e:

            conn.rollback()

            return str(e)

    return render_template(
    "Maintenance_record.html",
    flats=flats
    )


@app.route("/view_maintenance")
def view_maintenance():

    if "user" not in session:

        return redirect("/login")

    cursor.execute("""
    SELECT
    RECEIPT_NO,
    FID,
    PAYMENT_MODE,
    PAID_DATE,
    AMOUNT_PAID
    FROM MAINTENANCE_PAID
    ORDER BY PAID_DATE DESC
    """)

    maintenance=cursor.fetchall()

    return render_template(
    "view_maintenance.html",
    maintenance=maintenance
    )

@app.route("/add_expense",methods=["GET","POST"])
def add_expense():

    if "user" not in session:

        return redirect("/login")

    cursor.execute("""
    SELECT
    EXP_ID,
    DESCRIPTION
    FROM EXPENSE_HEADS
    ORDER BY DESCRIPTION
    """)

    expense_heads=cursor.fetchall()

    if request.method=="POST":

        try:

            exp_id=request.form["exp_id"]
            amount=request.form["amount"]
            payment_mode=request.form["payment_mode"]
            paid_date=request.form["paid_date"]
            remark=request.form["remark"]

            query="""
            INSERT INTO EXPENSES
            (
            EXP_ID,
            PAID_AMOUNT,
            PAID_DATE,
            PAYMENT_MODE,
            REMARK
            )
            VALUES
            (
            %s,
            %s,
            %s,
            %s,
            %s
            )
            """

            cursor.execute(
            query,
            (
            exp_id,
            amount,
            paid_date,
            payment_mode,
            remark
            )
            )

            conn.commit()

            return redirect("/view_expenses")

        except Exception as e:

            conn.rollback()

            return str(e)

    return render_template(
    "add_expense.html",
    expense_heads=expense_heads
    )


@app.route("/view_expenses")
def view_expenses():

    if "user" not in session:

        return redirect("/login")

    cursor.execute("""
    SELECT
    E.RECEIPT_NO,
    H.DESCRIPTION,
    E.PAID_AMOUNT,
    E.PAID_DATE,
    E.PAYMENT_MODE,
    E.REMARK
    FROM EXPENSES E
    JOIN EXPENSE_HEADS H
    ON E.EXP_ID=H.EXP_ID
    ORDER BY E.PAID_DATE DESC
    """)

    expenses=cursor.fetchall()

    return render_template(
    "view_expenses.html",
    expenses=expenses
    )


@app.route("/owner_details", methods=["GET", "POST"])
def owner():

    conn = psycopg2.connect(
        host="localhost",
        database="SMGRP",
        user="postgres",
        password="soham",
        port="5433"
    )

    cursor = conn.cursor()

    if request.method == "POST":

        fn = request.form["fn"]
        mn = request.form["mn"]
        ln = request.form["ln"]
        dob = request.form["DOB"]
        gender = request.form["gender"]
        occupation = request.form["occupation"]
        mobile = request.form["Mno"]
        email = request.form["Email"]
        aadhar = request.form["An"]

        fid = request.form["fid"]
        ownership_start = request.form["ownership_date"]

        cursor.execute("""
         UPDATE FLAT_OWNER
                       SET OWNERSHIP_END_DATE=DATE(%s)-1
                WHERE FID=%s 
                      and  OWNERSHIP_END_DATE is null
                      and OWNERSHIP_START_DATE <> %s """,
            (ownership_start,
            fid,
            ownership_start))

        cursor.execute("""
        INSERT INTO OWNER
        (
            FNAME,
            MNAME,
            LNAME,
            DOB,
            GENDER,
            OCCUPATION,
            MOBILE_NO,
            EMAIL_ID,
            AADHAR_NO
        )
        VALUES
        (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        RETURNING OID
        """,
        (
            fn,
            mn,
            ln,
            dob,
            gender,
            occupation,
            mobile,
            email,
            aadhar
        ))

        oid = cursor.fetchone()[0]

        cursor.execute("""
        INSERT INTO FLAT_OWNER
        (
            FID,
            OID,
            OWNERSHIP_START_DATE,
            OWNERSHIP_END_DATE
        )
        VALUES
        (%s,%s,%s,%s)
        """,
        (
            fid,
            oid,
            ownership_start,
            None
        ))

        conn.commit()

        cursor.close()
        conn.close()

        return redirect("/dashboard")

    cursor.execute("""
    SELECT FID
    FROM FLAT
    ORDER BY FID
    """)

    flats = cursor.fetchall()

    cursor.close()
    conn.close()

    return render_template(
        "owner_details.html",
        flats=flats
    )

if __name__=="__main__":

    app.run(
    debug=True
    )