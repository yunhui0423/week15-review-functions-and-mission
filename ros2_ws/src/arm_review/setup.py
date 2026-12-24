from setuptools import setup

package_name = 'arm_review'

setup(
    name=package_name,
    version='0.15.0',
    packages=[package_name],
    data_files=[
        ('share/ament_index/resource_index/packages', ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='Chun-An Ye',
    maintainer_email='171334@o365.tku.edu.tw',
    description='第十五週：總複習與現場實作作業（六個函式、一個整合任務）',
    license='Apache-2.0',
    entry_points={
        'console_scripts': [
            'review_check = arm_review.review_check:main',   # 實作 3、4 與作業第一段
            'system_check = arm_review.system_check:main',   # 實作 2：六項自動體檢
            'mission_run = arm_review.mission_run:main',     # 作業第二、三段
        ],
    },
)
