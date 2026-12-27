# 私人博客项目

基于Django 5.2.6开发的私人博客系统，支持Markdown编辑、标签管理、评论点赞等功能。

## 功能特点

### 1. 用户认证系统
- **登录功能** (`/users/login/`)：用户登录系统
- **注册功能** (`/users/register/`)：新用户注册（仅用于游客留言）
- **个人资料** (`/users/profile/`)：用户个人资料管理

### 2. 博客文章管理
- **文章列表** (`/blog/`)：展示所有已发布的文章，支持分页
- **文章详情** (`/blog/post/<int:pk>/`)：查看单篇文章详情
- **新建文章** (`/blog/post/new/`)：创建新文章（仅管理员）
- **编辑文章** (`/blog/post/<int:pk>/edit/`)：编辑已有文章（仅管理员）
- **发布文章** (`/blog/post/<int:pk>/publish/`)：发布文章（仅管理员）
- **删除文章** (`/blog/post/<int:pk>/delete/`)：删除文章（仅管理员）

### 3. 文章功能
- **Markdown支持**：使用Markdown语法编辑文章，支持实时预览
- **标签系统**：为文章添加标签，支持按标签筛选文章
- **标签编辑** (`/blog/tags/edit/`)：编辑所有标签（仅管理员）
- **归档功能** (`/blog/archive/`)：按月归档查看文章
- **搜索功能** (`/blog/search/`)：全文搜索文章标题、内容和标签

### 4. 互动功能
- **评论系统**：在文章详情页发表和查看评论
- **点赞功能**：对文章进行点赞/取消点赞，支持AJAX无刷新操作

### 5. 其他功能
- **按标签筛选** (`/blog/tag/<slug:tag_slug>/`)：查看特定标签下的所有文章

## 技术栈

- **后端**：Django 5.2.6
- **数据库**：SQLite（开发环境），PostgreSQL（生产环境，支持全文搜索）
- **前端**：Bootstrap 5
- **Markdown支持**：django-markdownx，自定义Markdown过滤器
- **标签系统**：django-taggit
- **代码高亮**：highlight.js
- **表单渲染**：Crispy Forms

## 项目结构

```
blog/
├── blog/                  # 博客应用
│   ├── models.py         # 数据模型
│   ├── views.py          # 视图函数
│   ├── forms.py          # 表单定义
│   ├── urls.py           # URL路由
│   └── templates/        # 模板文件
│       └── blog/
│           ├── base.html              # 基础模板
│           ├── post_list.html         # 文章列表
│           ├── post_detail.html       # 文章详情
│           ├── post_edit.html         # 文章编辑
│           ├── post_confirm_delete.html # 删除确认页面
│           ├── post_archive.html      # 归档页面
│           ├── post_list_by_tag.html  # 标签页面
│           ├── post_search.html       # 搜索页面
│           └── edit_tags.html         # 标签编辑页面
├── users/                # 用户应用
│   ├── models.py         # 用户模型
│   ├── views.py          # 用户视图
│   ├── forms.py          # 用户表单
│   ├── urls.py           # 用户URL
│   └── templates/        # 用户模板
│       └── users/
│           ├── login.html             # 登录页面
│           ├── register.html          # 注册页面
│           └── profile.html           # 个人资料页面
├── blog_project/         # 项目配置
│   ├── settings.py       # 项目设置
│   └── urls.py          # 项目URL
└── requirements.txt      # 依赖包列表
```

## 数据模型

### Post（文章）
- title: 文章标题（CharField，最大长度200字符）
- content: 文章内容（TextField，支持长文本）
- author: 作者（外键，关联到Django User模型）
- created_date: 创建日期（DateTimeField，默认为当前时间）
- published_date: 发布日期（DateTimeField，可为空）
- tags: 标签（TaggableManager，使用django-taggit管理）

### Comment（评论）
- post: 所属文章（外键，关联到Post模型，级联删除）
- author: 评论作者（外键，关联到Django User模型）
- content: 评论内容（TextField，支持长文本）
- created_date: 评论日期（DateTimeField，默认为当前时间）

### Like（点赞）
- post: 所点赞文章（外键，关联到Post模型，级联删除）
- user: 点赞用户（外键，关联到Django User模型）
- created_date: 点赞日期（DateTimeField，默认为当前时间）
- 联合约束：同一用户对同一文章只能点赞一次

### Profile（用户资料）
- user: 关联用户（一对一，关联到Django User模型）
- bio: 个人简介（TextField，可为空）
- avatar: 头像（ImageField，支持图片上传）
- birthday: 生日（DateField，可为空）

## 存储方式

### 数据库存储
- **开发环境**：使用SQLite数据库，数据库文件默认存储在`db.sqlite3`
- **生产环境**：推荐使用PostgreSQL数据库，支持全文搜索功能
- **存储位置**：数据库文件位于项目根目录，可通过`settings.py`中的`DATABASES`配置修改

### 用户存储
- **用户认证**：使用Django内置的User模型，存储在`auth_user`表中
- **密码存储**：使用PBKDF2算法加盐哈希存储，确保安全性
- **用户资料**：通过Profile模型扩展User模型，一对一关联存储额外信息
- **头像存储**：上传的头像文件存储在`MEDIA_ROOT`目录下，数据库中保存相对路径

### 帖子存储
- **文章内容**：使用TextField存储Markdown格式的文章内容
- **标签存储**：使用django-taggit库，标签存储在`taggit_tag`和`taggit_taggeditem`表中
- **图片存储**：文章中的图片通过Markdown语法引用，存储在`MEDIA_ROOT`目录
- **发布状态**：通过`published_date`字段控制文章是否发布，空值表示草稿

### 评论存储
- **评论内容**：使用TextField存储评论内容，支持Markdown格式
- **关联关系**：通过外键关联到Post和User模型，确保数据完整性
- **时间戳**：使用DateTimeField记录评论创建时间

### 点赞存储
- **关联关系**：通过外键关联到Post和User模型
- **唯一约束**：使用Meta类的unique_together确保同一用户对同一文章只能点赞一次
- **时间戳**：记录点赞时间，用于排序和统计

### 文件存储
- **媒体文件**：上传的头像、文章图片等存储在`MEDIA_ROOT`配置的目录
- **静态文件**：CSS、JavaScript等静态文件存储在`STATIC_ROOT`配置的目录
- **文件访问**：开发环境下通过Django开发服务器提供文件访问，生产环境需配置Web服务器

### 缓存存储
- **查询缓存**：Django ORM自动缓存查询结果，减少数据库访问
- **模板缓存**：可配置模板片段缓存，提高页面加载速度
- **会话存储**：使用数据库存储会话数据，可通过`SESSION_ENGINE`配置为缓存或文件

### 备份策略
- **数据库备份**：定期备份SQLite文件或PostgreSQL数据库
- **媒体文件备份**：备份`MEDIA_ROOT`目录下的所有上传文件
- **配置文件备份**：备份`settings.py`等关键配置文件

## 路由映射

| 功能 | URL | 方法 | 描述 |
|------|-----|------|------|
| 用户认证 | | | |
| 登录 | `/users/login/` | GET/POST | 用户登录 |
| 注册 | `/users/register/` | GET/POST | 用户注册 |
| 个人资料 | `/users/profile/` | GET/POST | 用户个人资料管理 |
| 博客文章 | | | |
| 文章列表 | `/blog/` | GET | 展示所有已发布文章 |
| 文章详情 | `/blog/post/<int:pk>/` | GET | 查看单篇文章详情 |
| 新建文章 | `/blog/post/new/` | GET/POST | 创建新文章（管理员） |
| 编辑文章 | `/blog/post/<int:pk>/edit/` | GET/POST | 编辑已有文章（管理员） |
| 发布文章 | `/blog/post/<int:pk>/publish/` | POST | 发布文章（管理员） |
| 删除文章 | `/blog/post/<int:pk>/delete/` | GET/POST | 删除文章（管理员） |
| 评论功能 | | | |
| 发表评论 | `/blog/post/<int:pk>/comment/` | POST | 发表评论 |
| 点赞功能 | | | |
| 点赞/取消点赞 | `/blog/post/<int:pk>/like/` | POST | AJAX点赞操作 |
| 其他功能 | | | |
| 归档查看 | `/blog/archive/` | GET | 按月归档查看文章 |
| 标签筛选 | `/blog/tag/<slug:tag_slug>/` | GET | 查看特定标签下的文章 |
| 标签编辑 | `/blog/tags/edit/` | GET/POST | 编辑所有标签（管理员） |
| 搜索功能 | `/blog/search/` | GET | 全文搜索文章 |

## 使用说明

### 本地开发环境

1. 克隆项目
```bash
git clone https://github.com/cutexin66/myBlog.git
cd myBlog
```

2. 创建虚拟环境
```bash
python -m venv venv
source venv/bin/activate  # Linux/Mac
venv\Scripts\activate     # Windows
```

3. 安装依赖
```bash
pip install -r requirements.txt
```

4. 配置环境变量

```bash
cp .env.example .env
```

至少修改`.env`中的`DJANGO_SECRET_KEY`；本地开发可将`DJANGO_DEBUG`设为`True`并配置`DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1`。`.env`已被Git忽略，不要提交。

5. 数据库迁移
```bash
python manage.py migrate
```

6. 创建超级用户（可选）
```bash
python manage.py createsuperuser
```

7. 运行开发服务器
```bash
python manage.py collectstatic --noinput
python manage.py runserver
```

8. 访问博客
打开浏览器访问 http://127.0.0.1:8000/

### Docker 与自动部署

仓库中的`Dockerfile`使用Gunicorn启动应用，WhiteNoise提供静态文件，SQLite数据库和媒体文件由环境变量指定到持久化目录。

本地构建运行示例：

```bash
docker build -t myblog:local .
docker run --rm -p 5000:5000 --env-file .env \
  -e DJANGO_DATA_DIR=/data -v "${PWD}/data:/data" myblog:local
```

生产环境在服务器的`/opt/myblog`下维护以下内容：

- `/opt/myblog/myblog.env`：生产环境变量，权限`600`，不提交到Git
- `/opt/myblog/data`：SQLite数据库和`media`目录
- `/opt/myblog/repo`：自动部署使用的仓库副本
- `/opt/myblog/backups`：每次部署前生成的SQLite备份

服务器通过`deploy/myblog-deploy.sh`和systemd timer每分钟检查一次GitHub的`main`分支。检测到新提交后，会先构建候选镜像并在5001端口用数据库副本做冒烟测试，再备份生产数据库并切换容器；新容器健康检查失败时会恢复旧容器。同一个失败提交不会反复重试，修复后重新提交即可，也可以运行`/usr/local/sbin/myblog-deploy --force`手动重试。

查看自动部署状态：

```bash
systemctl list-timers myblog-deploy.timer
systemctl status myblog-deploy.service
journalctl -u myblog-deploy.service -n 100 --no-pager
```

应用提供`/healthz/`健康检查端点。推送提交到`main`后通常一分钟内会自动部署；只有推送后的提交才会被服务器看到，单纯本地`git commit`不会触发部署。

### 服务器部署

#### 1. 初始化超级管理员

如果你需要创建一个新的超级管理员账号，可以使用以下命令：

```bash
python manage.py createsuperuser
```

按照提示输入用户名、邮箱和密码即可创建超级管理员账号。

#### 2. 删除所有数据库内容

如果你需要清空所有数据重新开始，可以按照以下步骤操作：

**方法一：使用Django命令删除所有数据**

```bash
# 删除所有应用的数据
python manage.py flush
```

这个命令会提示你确认，然后删除所有应用的数据，但保留数据库表结构。

**方法二：删除并重建数据库**

```bash
# 1. 删除数据库文件（SQLite）
rm db.sqlite3

# 2. 重新创建迁移文件
python manage.py makemigrations

# 3. 应用迁移，创建新的数据库
python manage.py migrate

# 4. 创建超级用户
python manage.py createsuperuser
```

**方法三：使用SQL命令清空表**

如果你只想删除特定应用的数据，可以使用以下SQL命令：

```bash
# 进入Django shell
python manage.py shell

# 在shell中执行以下代码
from django.contrib.auth.models import User
from blog.models import Post, Comment, Like
from taggit.models import Tag

# 删除所有文章
Post.objects.all().delete()

# 删除所有评论
Comment.objects.all().delete()

# 删除所有点赞
Like.objects.all().delete()

# 删除所有标签（可选）
Tag.objects.all().delete()

# 删除所有用户（可选，谨慎操作）
# User.objects.all().delete()
```

**方法四：使用数据库管理工具**

你可以使用SQLite浏览器或其他数据库管理工具直接打开`db.sqlite3`文件，然后删除表中的数据。

#### 3. 重置数据库后的注意事项

- 删除数据后，你可能需要重新创建超级管理员账号
- 所有用户需要重新注册
- 所有文章、评论、点赞等数据都会被永久删除，请谨慎操作
- 如果你使用的是PostgreSQL，可以使用`TRUNCATE TABLE`命令快速清空表

## 二次开发提示

如果你接手这个项目进行二次开发，以下是一些重要的提示：

### 1. 权限控制
- 当前系统使用`is_staff`字段控制管理员权限，只有管理员可以创建和编辑文章
- 如需修改权限系统，请检查`post_new`和`post_edit`视图中的权限检查逻辑

### 2. 标签系统
- 使用django-taggit库管理标签，支持自动标签提取和分类
- 标签输入使用逗号分隔，如"Django, Python, Web开发"
- 编辑文章时，标签的保存需要调用`form.save_m2m()`方法
- 可以通过`/blog/tags/edit/`页面管理所有标签

### 3. Markdown支持
- 使用自定义Markdown过滤器`blog_extras.py`处理Markdown内容
- 支持GitHub风格的Markdown语法，包括代码高亮
- 编辑器采用左右布局，左侧编辑，右侧实时预览

### 4. 搜索功能
- 使用PostgreSQL全文搜索，支持对标题、内容和标签的搜索
- 搜索结果按相关性排序
- 如需使用SQLite，需要替换为其他搜索方案

### 5. 评论系统
- 评论功能与文章关联，支持嵌套评论显示
- 评论内容同样支持Markdown渲染
- 只有登录用户可以发表评论

### 6. 性能优化
- 使用分页功能控制每页显示的文章数量（当前设置为5篇）
- 图片和静态文件建议使用CDN加速
- 数据库查询已优化，避免N+1查询问题

### 7. 扩展建议
- 可以添加文章分类功能，与标签系统形成互补
- 考虑添加草稿功能，支持文章保存为草稿状态
- 可以增加用户角色系统，支持不同级别的权限管理
- 添加RSS订阅功能，方便用户订阅最新文章
- 实现文章访问统计功能

### 8. 部署注意事项
- 生产环境建议使用PostgreSQL数据库
- 配置合适的静态文件处理策略
- 设置合适的缓存策略提高性能
- 注意跨域和安全设置

### 9. 代码风格
- 遵循Django官方编码规范
- 使用有意义的变量名和函数名
- 保持适当的注释和文档
- 使用模板继承和组件化思想组织前端代码

### 10. 测试建议
- 为核心功能编写单元测试
- 使用Django测试框架进行集成测试
- 测试不同用户权限下的功能表现
- 进行前端功能的浏览器兼容性测试

## 许可证

MIT License
