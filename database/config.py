# -*- coding: utf-8 -*-

from configparser import ConfigParser
import os

config_path = os.path.dirname(os.path.realpath(__file__))

def load_config(filename='database.ini', section='postgresql'):
    file_path=os.path.join(config_path,filename)
    parser = ConfigParser()
    parser.read(file_path)

    # get section, default to postgresql
    config = {}
    if parser.has_section(section):
        params = parser.items(section)
        for param in params:
            config[param[0]] = param[1]
    else:
        raise Exception('Section {0} not found in the {1} file'.format(section, filename))
    
    return config

if __name__ == '__main__':
    config = load_config()
    print(config)