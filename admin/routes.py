from flask import render_template, request, redirect, url_for, session, current_app
from admin import admin_bp
from admin.auth import admin_login_required
from models import db
from models.admin_user import AdminUser
from models.cuisine import Cuisine
from models.dish import Dish
from models.ingredient import Ingredient
from models.step import Step
from models.user import User
from services.upload_service import save_upload, delete_upload


@admin_bp.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username', '')
        password = request.form.get('password', '')
        admin = AdminUser.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            session['admin_logged_in'] = True
            session['admin_username'] = username
            return redirect(url_for('admin.dashboard'))
        return render_template('login.html', error='用户名或密码错误')
    return render_template('login.html')


@admin_bp.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('admin.login'))


@admin_bp.route('/')
@admin_login_required
def dashboard():
    dish_count = Dish.query.count()
    online_dish_count = Dish.query.filter_by(status='上架').count()
    cuisine_count = Cuisine.query.count()
    user_count = User.query.count()
    return render_template('dashboard.html',
                           dish_count=dish_count,
                           online_dish_count=online_dish_count,
                           cuisine_count=cuisine_count,
                           user_count=user_count)


@admin_bp.route('/cuisines', methods=['GET', 'POST'])
@admin_login_required
def cuisines():
    if request.method == 'POST':
        name = request.form.get('name', '')
        province = request.form.get('province', '')
        description = request.form.get('description', '')
        sort_order = request.form.get('sort_order', 0, type=int)
        if name and province:
            cuisine = Cuisine(name=name, province=province,
                              description=description, sort_order=sort_order)
            db.session.add(cuisine)
            db.session.commit()
    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('cuisines.html', cuisines=cuisines_list)


@admin_bp.route('/cuisines/<int:cuisine_id>/delete')
@admin_login_required
def delete_cuisine(cuisine_id):
    cuisine = Cuisine.query.get(cuisine_id)
    if cuisine:
        db.session.delete(cuisine)
        db.session.commit()
    return redirect(url_for('admin.cuisines'))


@admin_bp.route('/dishes', methods=['GET', 'POST'])
@admin_login_required
def dishes():
    if request.method == 'POST':
        name = request.form.get('name', '')
        cuisine_id = request.form.get('cuisine_id', type=int)
        if name and cuisine_id:
            cuisine = Cuisine.query.get(cuisine_id)
            dish = Dish(
                name=name,
                cuisine_id=cuisine_id,
                province=cuisine.province if cuisine else '',
                cooking_time=request.form.get('cooking_time', 30, type=int),
                difficulty=request.form.get('difficulty', '中等'),
                taste=request.form.get('taste', ''),
                description=request.form.get('description', ''),
                tips=request.form.get('tips', ''),
            )
            file = request.files.get('cover_image')
            if file and file.filename:
                url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                     current_app.config['ALLOWED_EXTENSIONS'])
                if url:
                    dish.cover_image = url

            db.session.add(dish)
            db.session.flush()

            ingredients_text = request.form.get('ingredients', '')
            for i, line in enumerate(ingredients_text.strip().split('\n')):
                line = line.strip()
                if line:
                    parts = [p.strip() for p in line.split(',')]
                    if len(parts) >= 2:
                        db.session.add(Ingredient(
                            dish_id=dish.id,
                            name=parts[0],
                            amount=parts[1] if len(parts) > 1 else '',
                            type=parts[2] if len(parts) > 2 else '主料',
                            sort_order=i
                        ))

            steps_text = request.form.get('steps', '')
            for i, line in enumerate(steps_text.strip().split('\n')):
                line = line.strip()
                if line:
                    db.session.add(Step(
                        dish_id=dish.id,
                        step_number=i + 1,
                        content=line
                    ))

            db.session.commit()

    dishes_list = Dish.query.order_by(Dish.id.desc()).all()
    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('dishes.html', dishes=dishes_list, cuisines=cuisines_list)


@admin_bp.route('/dishes/<int:dish_id>/toggle')
@admin_login_required
def toggle_dish(dish_id):
    dish = Dish.query.get(dish_id)
    if dish:
        dish.status = '下架' if dish.status == '上架' else '上架'
        db.session.add(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))


@admin_bp.route('/dishes/<int:dish_id>/delete')
@admin_login_required
def delete_dish(dish_id):
    dish = Dish.query.get(dish_id)
    if dish:
        if dish.cover_image:
            delete_upload(dish.cover_image, current_app.config['UPLOAD_FOLDER'])
        Ingredient.query.filter_by(dish_id=dish_id).delete()
        Step.query.filter_by(dish_id=dish_id).delete()
        db.session.delete(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))
