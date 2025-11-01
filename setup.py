from setuptools import setup, find_packages

setup(
    name="thermal_mcmc",
    version="0.1.0",
    description="MCMC-based thermal conductivity estimation from coupon tests",
    author="Your Name",
    packages=find_packages(),
    install_requires=[
        "numpy>=1.24.0",
        "pandas>=2.0.0",
        "scipy>=1.10.0",
        "pyyaml>=6.0",
        "matplotlib>=3.7.0",
        "seaborn>=0.12.0",
        "pymc>=5.10.0",
        "arviz>=0.17.0",
        "corner>=2.2.0",
        "jinja2>=3.1.0",
        "tqdm>=4.65.0",
        "pytensor>=2.18.0",
    ],
    python_requires=">=3.8",
)
