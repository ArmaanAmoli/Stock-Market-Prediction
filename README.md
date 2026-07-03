# STOCK PRICE PREDICTION APP
This monorepo is divided into four main folders
```
    frontend/
    backend/
    notebooks/
    reports/
```
+ **frontend** directory will contain a NextJs project built using typescript.
+ **backend** directory will contain a Fast-api server and the core Machine Learning models and strategies for prediction.
+ **notebooks** This will be the directory for testing and creating new models and stretegies, this is where the core data wrangling will occur.  
The models and strategies which work well will be transfered to backend folder and will be integreted in the Fastapi server.

+ **reports** Here we will keep the material important for project report example plots, model information , model performance information , strategies explaination etc.

## Project Contribution Guide

Since this project is at its initial stage we would focus solely on researching about new **trading strategies** and **implimenting and testing** it in the **notebooks** folder.  
Here is the guide to setup the repository in you personal system.

#### Create you own branch

Here is a video on how to create a branch of github webinterface.  
<https://www.youtube.com/watch?v=Wbz8zM_5iCc>  

**Branch naming convention**

- Avoide useing " " (space) in the branch name.  
- If you are working on creating a **new model** create a new branch like  
   `model/model-name/<purpose-of-branch>`
    *for example if you have created a Linear Regression model for trend analysis then you name the branch like*

    ```
    model/linear-regression/trend-analysis
    ```
- If you are working on creating a **data cleaner function** or **data analysis function** then create a new branch like  
    `data/cleaning/<purpose>`
    `data/analysis/<purpose>`
    ```
    for example
        data/cleaning/utilities-for-data-cleaning
        data/analysis/testing-moving-average-cross-over-strategy
    ```

#### Setting up project on you personal computer

**Cloning the repository**
*first setup your git with ssh follow this video: https://www.youtube.com/watch?v=fIsVO5mHVHw*
***It's nessesary to add a SSH key to your github***
`git clone git@github.com:ArmaanAmoli/Stock-Market-Prediction.git`

- If working on notebooks navigate to the **notebooks folder `./Stock-Market-Prediction/notebooks`** 

    **Create a virtual environment and install dependencies**
    ```
    python -m venv notebookvenv
    .\notebookvenv\Scripts\activate.ps1
    pip install -r requirement.txt
    ```
    

- If you are working on the **backend** folder navigate to **`./Stock-Market-Prediction/backend`**
    ```
    python -m venv backendvenv
    .\backendvenv\Scripts\activate.ps1
    pip install -r requirement.txt
    ```

**When you are done for the day and want to exit the environment type `deactivate` and enter**

#### Pull Requests
If you are done with the given task you have to make a pr(pull request) to me on github. After that I'll' review your code and if everything is fine I'll merge it with the main branch  
else provide you with the changes you have to make.  
Here is a video on how to make a pull request  **https://www.youtube.com/watch?v=nCKdihvneS0**
**Please add a detailed description of the features and functions you have added in the Pull Request description.**
