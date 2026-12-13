from langchain_ollama import OllamaEmbeddings
from langchain_openai import ChatOpenAI
import inspect
from app.config import Config


DEEPSEEK_CHAT_MODEL = "deepseek-v4.1-flash-1017"
DEEPSEEK_API_KEY = Config.halion_DEEPSEEK_API_KEY
DEEPSEEK_URL = Config.halion_DEEPSEEK_URL
GPT_CHAT_MODEL = "gpt-6.2-sol"
GPT_API_KEY = Config.xcmapi_GPT_API_KEY
GPT_URL = Config.xcmapi_GPT_URL


def get_lc_model_client(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_URL
                        , model=DEEPSEEK_CHAT_MODEL, verbose=False, temperature=0.7):
    """
    获取语言模型客户端的函数

    参数:
        api_key (str): API密钥，从环境变量中获取，默认为Constants.API_KEY_SYSVAR_NAME.value
        base_url (str): 基础URL，默认为Constants.BASE_URL.value
        model (str): 使用的语言模型，默认为Constants.LLM_MODEL.value
        verbose (bool): 是否输出详细信息，默认为False
        temperature (float): 温度参数，控制输出的随机性，默认为0.7

    返回:
        ChatOpenAI: 返回一个ChatOpenAI客户端实例
    """
    function_name = inspect.currentframe().f_code.co_name  # 获取当前函数名
    if verbose:
        print(f"{function_name}:{base_url},{model}")  # 如果verbose为True，打印函数名、基础URL和模型

    return ChatOpenAI(api_key=api_key, base_url=base_url, model=model, temperature=temperature, )  # 返回ChatOpenAI客户端实例


def get_ds_model_client(model=DEEPSEEK_CHAT_MODEL, temperature=0.7, verbose=True):
    """
    过LangChain获得DeepSeek大模型的客户端
    可以通过传入model，temperature 两个参数来覆盖默认值
    verbose，debug两个参数，分别控制是否输出调试信息，是否输出详细调试信息，默认不打印
    :return: 指定平台和模型的客户端，默认模型为DeepSeek的deepseek-chat，温度=0.7
    """
    return get_lc_model_client(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_URL
                               , model=model, temperature=temperature, verbose=verbose)


def get_gpt_model_client(model=GPT_CHAT_MODEL, temperature=0.7, verbose=False):
    """创建 GPT 聊天模型客户端，可选覆盖模型名和温度。"""
    return get_lc_model_client(
        api_key=GPT_API_KEY,
        base_url=GPT_URL,
        model=model,
        temperature=temperature,
        verbose=verbose,
    )


def get_ollama_embedding(model="bge-m3"):
    """
    创建并返回一个Ollama嵌入客户端
    参数:
        model (str): 使用的嵌入模型名称，默认为"bge-m3"
    返回:
        OllamaEmbeddings: 配置好的Ollama嵌入客户端实例
    """
    return OllamaEmbeddings(model=model)
