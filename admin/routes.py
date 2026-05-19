from flask import render_template, request, redirect, url_for, session, current_app
from sqlalchemy import func
from admin import admin_bp
from admin.auth import admin_login_required
from models import db
from models.admin_user import AdminUser
from models.cuisine import Cuisine
from models.dish import Dish
from models.favorite import Favorite
from models.browse_history import BrowseHistory
from models.ingredient import Ingredient
from models.ingredient_library import IngredientLibrary
from models.step import Step
from models.user import User
from services.upload_service import save_upload, delete_upload
from services.dish_service import refresh_featured_dishes


@admin_bp.route('/web')
def web_app():
    return render_template('web.html')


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


# === 食材库管理 ===
@admin_bp.route('/ingredient-library', methods=['GET', 'POST'])
@admin_login_required
def ingredient_library():
    if request.method == 'POST':
        name = request.form.get('name', '')
        category = request.form.get('category', '主料')
        description = request.form.get('description', '')
        if name:
            if IngredientLibrary.query.filter_by(name=name).first():
                return _render_library('该食材已存在', 'error')
            lib = IngredientLibrary(name=name, category=category, description=description)
            file = request.files.get('image')
            if file and file.filename:
                url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                     current_app.config['ALLOWED_EXTENSIONS'])
                if url: lib.image = url
            db.session.add(lib)
            db.session.commit()
            return redirect(url_for('admin.ingredient_library', msg='食材已添加'))
    return _render_library()


def _render_library(flash='', flash_type='msg'):
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    cat_filter = request.args.get('category', '', type=str)
    page_size = 30

    q = IngredientLibrary.query
    if search:
        q = q.filter(IngredientLibrary.name.like(f'%{search}%'))
    if cat_filter:
        q = q.filter_by(category=cat_filter)

    total = q.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    items = q.order_by(IngredientLibrary.category, IngredientLibrary.name).offset(
        (page - 1) * page_size).limit(page_size).all()

    kwargs = {'items': items, 'page': page, 'total_pages': total_pages,
              'total': total, 'search': search, 'cat_filter': cat_filter}
    if flash:
        kwargs[flash_type] = flash
    return render_template('ingredient_library.html', **kwargs)


@admin_bp.route('/ingredient-library/<int:item_id>/edit', methods=['GET', 'POST'])
@admin_login_required
def edit_library_item(item_id):
    item = db.session.get(IngredientLibrary, item_id)
    if not item:
        return redirect(url_for('admin.ingredient_library'))

    if request.method == 'POST':
        name = request.form.get('name', '')
        if name and name != item.name:
            if IngredientLibrary.query.filter_by(name=name).first():
                return render_template('ingredient_library_edit.html',
                                       item=item, error='该名称已存在')
            item.name = name
        item.category = request.form.get('category', item.category)
        item.description = request.form.get('description', item.description)

        file = request.files.get('image')
        if file and file.filename:
            if item.image:
                delete_upload(item.image, current_app.config['UPLOAD_FOLDER'])
            url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                 current_app.config['ALLOWED_EXTENSIONS'])
            if url: item.image = url

        db.session.commit()
        return redirect(url_for('admin.ingredient_library', msg=f'食材 {item.name} 已更新'))

    return render_template('ingredient_library_edit.html', item=item)


@admin_bp.route('/ingredient-library/<int:item_id>/delete', methods=['POST'])
@admin_login_required
def delete_library_item(item_id):
    item = db.session.get(IngredientLibrary, item_id)
    if item:
        if item.image:
            delete_upload(item.image, current_app.config['UPLOAD_FOLDER'])
        db.session.delete(item)
        db.session.commit()
    return redirect(url_for('admin.ingredient_library', msg='食材已删除'))


@admin_bp.route('/refresh-recommend', methods=['POST'])
@admin_login_required
def refresh_recommend():
    count = refresh_featured_dishes(8)
    return redirect(url_for('admin.dashboard', msg=f'已刷新推荐！随机选取了 {count} 道菜作为今日推荐'))


@admin_bp.route('/import-recipes', methods=['GET', 'POST'])
@admin_login_required
def import_recipes():
    """批量导入菜谱"""
    import json
    result = None
    if request.method == 'POST':
        json_text = request.form.get('recipes_json', '')
        try:
            recipes = json.loads(json_text)
            if not isinstance(recipes, list):
                recipes = [recipes]
            added, skipped = 0, 0
            for item in recipes:
                cuisine_name = item.get('cuisine', '')
                dish_data = item.get('dish', item)
                cuisine = Cuisine.query.filter_by(name=cuisine_name).first()
                if not cuisine:
                    cuisine = Cuisine.query.first()  # fallback
                if not cuisine:
                    skipped += 1
                    continue
                existing = Dish.query.filter_by(name=dish_data['name'], cuisine_id=cuisine.id).first()
                if existing:
                    skipped += 1
                    continue
                dish = Dish(
                    name=dish_data['name'], cuisine_id=cuisine.id,
                    province=cuisine.province,
                    cooking_time=dish_data.get('cooking_time', 30),
                    difficulty=dish_data.get('difficulty', '中等'),
                    taste=dish_data.get('taste', ''),
                    description=dish_data.get('description', ''),
                    tips=dish_data.get('tips', ''),
                    cover_image=dish_data.get('cover_image', ''),
                    status='上架'
                )
                db.session.add(dish)
                db.session.flush()
                for i, ing in enumerate(dish_data.get('ingredients', [])):
                    db.session.add(Ingredient(
                        dish_id=dish.id, name=ing[0], amount=ing[1],
                        type=ing[2] if len(ing) > 2 else '主料', sort_order=i
                    ))
                for i, step in enumerate(dish_data.get('steps', [])):
                    db.session.add(Step(dish_id=dish.id, step_number=i+1, content=step))
                added += 1
            db.session.commit()
            result = f'成功导入 {added} 道菜谱，跳过 {skipped} 道（重复或无菜系）'
        except json.JSONDecodeError as e:
            result = f'JSON 格式错误: {e}'
        except Exception as e:
            result = f'导入失败: {e}'

    return render_template('import_recipes.html', result=result)


@admin_bp.route('/users')
@admin_login_required
def users():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    page_size = 20

    # Count total matching users (without group by)
    count_query = User.query
    if search:
        count_query = count_query.filter(User.nickname.like(f'%{search}%'))
    total = count_query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)

    # Single query with joins to avoid N+1
    query = db.session.query(
        User,
        func.count(func.distinct(Favorite.id)).label('fav_count'),
        func.count(func.distinct(BrowseHistory.id)).label('hist_count')
    ).outerjoin(Favorite, Favorite.user_id == User.id)\
     .outerjoin(BrowseHistory, BrowseHistory.user_id == User.id)\
     .group_by(User.id)\
     .order_by(User.created_at.desc())

    if search:
        query = query.filter(User.nickname.like(f'%{search}%'))

    raw_results = query.offset((page - 1) * page_size).limit(page_size).all()

    user_stats = [{'user': r[0], 'fav_count': r[1], 'hist_count': r[2]} for r in raw_results]

    return render_template('users.html', user_stats=user_stats,
                           page=page, total_pages=total_pages, total=total, search=search)


@admin_bp.route('/users/<int:user_id>/edit', methods=['GET', 'POST'])
@admin_login_required
def edit_user(user_id):
    user = db.session.get(User, user_id)
    if not user:
        return redirect(url_for('admin.users'))

    if request.method == 'POST':
        nickname = request.form.get('nickname', '').strip()
        username = request.form.get('username', '').strip()
        avatar = request.form.get('avatar', '').strip()

        if nickname:
            user.nickname = nickname
        if username and username != user.username:
            if User.query.filter_by(username=username).first():
                return render_template('user_edit.html', user=user, error='该账号已被使用')
            user.username = username

        file = request.files.get('avatar_file')
        if file and file.filename:
            if user.avatar and user.avatar.startswith('/static/uploads/'):
                delete_upload(user.avatar, current_app.config['UPLOAD_FOLDER'])
            url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                 current_app.config['ALLOWED_EXTENSIONS'])
            if url:
                user.avatar = url
        elif avatar:
            user.avatar = avatar

        # 密码修改（可选）
        new_password = request.form.get('password', '')
        if new_password:
            user.set_password(new_password)

        db.session.commit()
        return redirect(url_for('admin.users', msg=f'用户 {user.nickname} 已更新'))

    return render_template('user_edit.html', user=user)


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_login_required
def delete_user(user_id):
    user = db.session.get(User, user_id)
    if user:
        # 删除关联数据
        Favorite.query.filter_by(user_id=user_id).delete()
        BrowseHistory.query.filter_by(user_id=user_id).delete()
        db.session.delete(user)
        db.session.commit()
    return redirect(url_for('admin.users', msg='用户已删除'))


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
    featured_count = Dish.query.filter_by(is_featured=True, status='上架').count()
    msg = request.args.get('msg', '')
    return render_template('dashboard.html',
                           dish_count=dish_count,
                           online_dish_count=online_dish_count,
                           cuisine_count=cuisine_count,
                           user_count=user_count,
                           featured_count=featured_count,
                           msg=msg)


@admin_bp.route('/cuisines', methods=['GET', 'POST'])
@admin_login_required
def cuisines():
    if request.method == 'POST':
        name = request.form.get('name', '')
        province = request.form.get('province', '')
        description = request.form.get('description', '')
        sort_order = request.form.get('sort_order', 0, type=int)
        if name and province:
            # Check for duplicate
            existing = Cuisine.query.filter_by(name=name, province=province).first()
            if existing:
                cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
                return render_template('cuisines.html', cuisines=cuisines_list,
                                       error='该菜系已存在')
            cuisine = Cuisine(name=name, province=province,
                              description=description, sort_order=sort_order)
            db.session.add(cuisine)
            db.session.commit()
            return redirect(url_for('admin.cuisines'))
        else:
            cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
            return render_template('cuisines.html', cuisines=cuisines_list,
                                   error='请填写菜系名称和省份')
    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('cuisines.html', cuisines=cuisines_list)


@admin_bp.route('/cuisines/<int:cuisine_id>/delete', methods=['POST'])
@admin_login_required
def delete_cuisine(cuisine_id):
    cuisine = db.session.get(Cuisine, cuisine_id)
    if cuisine:
        dish_count = Dish.query.filter_by(cuisine_id=cuisine_id).count()
        if dish_count > 0:
            return redirect(url_for('admin.cuisines', error=f'菜系「{cuisine.name}」下有 {dish_count} 道菜谱，请先删除或迁移菜谱'))
        db.session.delete(cuisine)
        db.session.commit()
    return redirect(url_for('admin.cuisines'))


@admin_bp.route('/cuisines/<int:cuisine_id>/edit', methods=['GET', 'POST'])
@admin_login_required
def edit_cuisine(cuisine_id):
    cuisine = db.session.get(Cuisine, cuisine_id)
    if not cuisine:
        return redirect(url_for('admin.cuisines'))

    if request.method == 'POST':
        name = request.form.get('name', '')
        province = request.form.get('province', '')
        if name and province:
            # Check for duplicate (excluding current)
            existing = Cuisine.query.filter_by(name=name, province=province).first()
            if existing and existing.id != cuisine.id:
                cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
                return render_template('cuisine_edit.html', cuisine=cuisine,
                                       cuisines=cuisines_list, error='该菜系已存在')
            cuisine.name = name
            cuisine.province = province
            cuisine.description = request.form.get('description', '')
            cuisine.sort_order = request.form.get('sort_order', 0, type=int)
            db.session.commit()
            return redirect(url_for('admin.cuisines'))
        else:
            cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
            return render_template('cuisine_edit.html', cuisine=cuisine,
                                   cuisines=cuisines_list, error='请填写菜系名称和省份')

    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    return render_template('cuisine_edit.html', cuisine=cuisine, cuisines=cuisines_list,
                           error=request.args.get('error', ''))


@admin_bp.route('/dishes', methods=['GET', 'POST'])
@admin_login_required
def dishes():
    if request.method == 'POST':
        name = request.form.get('name', '')
        cuisine_id = request.form.get('cuisine_id', type=int)
        if name and cuisine_id:
            cuisine = db.session.get(Cuisine, cuisine_id)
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
            uploaded_images = request.files.getlist('ingredient_images')
            ingredient_images = []
            for f in uploaded_images:
                if f and f.filename:
                    url, _ = save_upload(f, current_app.config['UPLOAD_FOLDER'],
                                         current_app.config['ALLOWED_EXTENSIONS'])
                    ingredient_images.append(url or '')
                else:
                    ingredient_images.append('')

            for i, line in enumerate(ingredients_text.strip().split('\n')):
                line = line.strip()
                if not line:
                    continue
                parts = [p.strip() for p in line.split(',')]
                if len(parts) >= 2:
                    img_url = ''
                    if i < len(ingredient_images) and ingredient_images[i]:
                        img_url = ingredient_images[i]
                    elif len(parts) > 3 and parts[3]:
                        img_url = parts[3]
                    db.session.add(Ingredient(
                        dish_id=dish.id, name=parts[0],
                        amount=parts[1] if len(parts) > 1 else '',
                        type=parts[2] if len(parts) > 2 else '主料',
                        image=img_url, sort_order=i
                    ))

            steps_text = request.form.get('steps', '')
            uploaded_step_images = request.files.getlist('step_images')
            step_image_urls = []
            for f in uploaded_step_images:
                if f and f.filename:
                    url, _ = save_upload(f, current_app.config['UPLOAD_FOLDER'],
                                         current_app.config['ALLOWED_EXTENSIONS'])
                    step_image_urls.append(url or '')
                else:
                    step_image_urls.append('')

            for i, line in enumerate(steps_text.strip().split('\n')):
                line = line.strip()
                if line:
                    img_url = step_image_urls[i] if i < len(step_image_urls) and step_image_urls[i] else ''
                    db.session.add(Step(
                        dish_id=dish.id, step_number=i + 1, content=line, image=img_url
                    ))

            dish.is_featured = request.form.get('is_featured') == '1'

            db.session.commit()
            return redirect(url_for('admin.dishes'))

        # Validation failed - render with error
        page = request.args.get('page', 1, type=int)
        search = request.args.get('search', '', type=str)
        page_size = 15
        query = Dish.query
        if search:
            query = query.filter(Dish.name.like(f'%{search}%'))
        total = query.count()
        total_pages = max(1, (total + page_size - 1) // page_size)
        dishes_list = query.order_by(Dish.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
        cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
        ingredient_library = IngredientLibrary.query.order_by(
            IngredientLibrary.category, IngredientLibrary.name).all()
        return render_template('dishes.html', dishes=dishes_list, cuisines=cuisines_list,
                               ingredient_library=ingredient_library,
                               page=page, total_pages=total_pages, total=total, search=search,
                               error='请填写菜品名称并选择菜系')

    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '', type=str)
    page_size = 15

    query = Dish.query
    if search:
        query = query.filter(Dish.name.like(f'%{search}%'))

    total = query.count()
    total_pages = max(1, (total + page_size - 1) // page_size)
    dishes_list = query.order_by(Dish.id.desc()).offset((page - 1) * page_size).limit(page_size).all()
    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    ingredient_library = IngredientLibrary.query.order_by(
        IngredientLibrary.category, IngredientLibrary.name).all()
    return render_template('dishes.html', dishes=dishes_list, cuisines=cuisines_list,
                           ingredient_library=ingredient_library,
                           page=page, total_pages=total_pages, total=total, search=search)


@admin_bp.route('/dishes/<int:dish_id>/edit', methods=['GET', 'POST'])
@admin_login_required
def edit_dish(dish_id):
    dish = db.session.get(Dish, dish_id)
    if not dish:
        return redirect(url_for('admin.dishes'))

    if request.method == 'POST':
        dish.name = request.form.get('name', dish.name)
        cuisine_id = request.form.get('cuisine_id', type=int)
        if cuisine_id:
            cuisine = db.session.get(Cuisine, cuisine_id)
            dish.cuisine_id = cuisine_id
            dish.province = cuisine.province if cuisine else dish.province
        dish.cooking_time = request.form.get('cooking_time', dish.cooking_time, type=int)
        dish.difficulty = request.form.get('difficulty', dish.difficulty)
        dish.taste = request.form.get('taste', dish.taste)
        dish.description = request.form.get('description', dish.description)
        dish.tips = request.form.get('tips', dish.tips)

        file = request.files.get('cover_image')
        if file and file.filename:
            url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                 current_app.config['ALLOWED_EXTENSIONS'])
            if url:
                if dish.cover_image:
                    delete_upload(dish.cover_image, current_app.config['UPLOAD_FOLDER'])
                dish.cover_image = url

        # Capture old images before deleting
        old_ing_images = {}
        for old_ing in Ingredient.query.filter_by(dish_id=dish.id).all():
            old_ing_images[old_ing.sort_order] = old_ing.image
        old_step_images = {}
        for old_s in Step.query.filter_by(dish_id=dish.id).all():
            old_step_images[old_s.step_number] = old_s.image

        Ingredient.query.filter_by(dish_id=dish.id).delete()
        Step.query.filter_by(dish_id=dish.id).delete()

        # Parse individual ingredient rows: ing_name_N, ing_amount_N, ing_type_N, ing_img_N
        i = 0
        while True:
            name = request.form.get(f'ing_name_{i}', '').strip()
            if not name:
                break
            amount = request.form.get(f'ing_amount_{i}', '').strip()
            itype = request.form.get(f'ing_type_{i}', '主料').strip()

            img_url = old_ing_images.get(i, '')
            file = request.files.get(f'ing_img_{i}')
            if file and file.filename:
                url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                     current_app.config['ALLOWED_EXTENSIONS'])
                if url:
                    if img_url: delete_upload(img_url, current_app.config['UPLOAD_FOLDER'])
                    img_url = url

            db.session.add(Ingredient(
                dish_id=dish.id, name=name, amount=amount, type=itype,
                image=img_url, sort_order=i
            ))
            i += 1

        # Parse individual step rows: step_content_N, step_img_N
        s = 0
        while True:
            content = request.form.get(f'step_content_{s}', '').strip()
            if not content:
                break
            step_num = s + 1
            img_url = old_step_images.get(step_num, '')
            file = request.files.get(f'step_img_{s}')
            if file and file.filename:
                url, _ = save_upload(file, current_app.config['UPLOAD_FOLDER'],
                                     current_app.config['ALLOWED_EXTENSIONS'])
                if url:
                    if img_url: delete_upload(img_url, current_app.config['UPLOAD_FOLDER'])
                    img_url = url

            db.session.add(Step(
                dish_id=dish.id, step_number=step_num, content=content, image=img_url
            ))
            s += 1

        # Handle is_featured
        dish.is_featured = request.form.get('is_featured') == '1'

        db.session.add(dish)
        db.session.commit()
        return redirect(url_for('admin.dishes'))

    cuisines_list = Cuisine.query.order_by(Cuisine.sort_order).all()
    ingredient_library = IngredientLibrary.query.order_by(
        IngredientLibrary.category, IngredientLibrary.name).all()
    return render_template('dish_edit.html', dish=dish, cuisines=cuisines_list,
                           ingredient_library=ingredient_library)


@admin_bp.route('/dishes/<int:dish_id>/toggle', methods=['POST'])
@admin_login_required
def toggle_dish(dish_id):
    dish = db.session.get(Dish, dish_id)
    if dish:
        dish.status = '下架' if dish.status == '上架' else '上架'
        db.session.add(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))


@admin_bp.route('/dishes/<int:dish_id>/delete', methods=['POST'])
@admin_login_required
def delete_dish(dish_id):
    dish = db.session.get(Dish, dish_id)
    if dish:
        if dish.cover_image:
            delete_upload(dish.cover_image, current_app.config['UPLOAD_FOLDER'])
        Ingredient.query.filter_by(dish_id=dish_id).delete()
        Step.query.filter_by(dish_id=dish_id).delete()
        db.session.delete(dish)
        db.session.commit()
    return redirect(url_for('admin.dishes'))
